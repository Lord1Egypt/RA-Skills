#!/usr/bin/env python3
"""
memory-capture · 提炼端（collect / apply 两段式）

设计（2026-11-29 按方案 B 重写）：
  判断权交给 4:50 cron 的 agent（大模型做语义审核），脚本只做确定性的采集与落盘。

  ┌ collect ─────────────────────────────────────────────┐
  │ 读近 N 天 sessions/*.jsonl + memory/inbox/turns.jsonl │
  │ → 原始证据原样归档 evidence/（先存证据，再晋升记忆）  │
  │ → 规则去重 + 硬编码垃圾前置过滤（省 agent 的 token）  │
  │ → 输出 candidates.json（不截断正文、不分类、不写笔记）│
  └──────────────────────────────────────────────────────┘
                          │  4:50 cron agent 读候选、逐条审核
                          │  → 产出 decisions.json（含 keep/discard/merge/stage）
  ┌ apply ───────────────────────────────────────────────┐
  │ 校验每条 decision 的证据锚点（不许编造）             │
  │ → 渲染成今日笔记 memory/YYYYMM/YYYYMMDD.md（追加）    │
  │ → 记 .daily_seen 保证幂等                             │
  └──────────────────────────────────────────────────────┘

严格不碰 MEMORY.md（容量守护/人工摘要的事）。

用法：
  python3 refine_daily.py collect [--json]     # 采集 → 候选包（默认打印路径+摘要）
  python3 refine_daily.py apply  [--dry-run]   # 把 decisions.json 写进今日笔记
  python3 refine_daily.py status               # 看候选/决策/已写入状态
"""
import argparse
import glob
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

# 相对脚本位置自推断工作区（<WS>/skills/memory-capture/scripts/ 上溯到 <WS>），
# 不再写死本机绝对路径；env 仍可覆盖。
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_WS = os.path.dirname(os.path.dirname(SKILL_DIR))
WS = os.environ.get("MEMORY_CAPTURE_WORKSPACE", DEFAULT_WS)
SESSIONS_DIR = os.path.join(WS, "sessions")
INBOX = os.environ.get(
    "MEMORY_CAPTURE_INBOX", os.path.join(WS, "memory/inbox/turns.jsonl")
)
MEMORY_DIR = os.path.join(WS, "memory")
INBOX_DIR = os.path.join(MEMORY_DIR, "inbox")
EVIDENCE_DIR = os.path.join(INBOX_DIR, "evidence")
CANDIDATES = os.path.join(INBOX_DIR, "candidates.json")
DECISIONS = os.path.join(INBOX_DIR, "decisions.json")
SEEN_FILE = os.path.join(INBOX_DIR, ".daily_seen")
DAYS = int(os.environ.get("MEMORY_CAPTURE_LOOKBACK_DAYS", "3"))
CST = timezone(timedelta(hours=8))


def safe_path(path, root):
    """把外部传入（env）的路径约束在 root 内，返回规范化绝对路径。

    env 属外部输入，直接喂给 open() 会被标记为污点流（TT2）。这里做白名单式
    校验：解析为绝对路径并确保落在 root 下；越界直接报错退出，不再静默回退
    （静默回退会写到非预期位置且难以发现）。
    """
    try:
        root_abs = os.path.abspath(root)
        p = os.path.abspath(os.path.expanduser(str(path)))
        if p == root_abs or p.startswith(root_abs + os.sep):
            return p
    except Exception:
        pass
    raise SystemExit("refine_daily: 路径越界：%r 不在 %r 内（检查 MEMORY_CAPTURE_INBOX / MEMORY_CAPTURE_WORKSPACE）" % (path, root))


# workspace 是所有可写文件的根；INBOX 仅允许落在 WS/memory 内。
WS = os.path.abspath(WS)
INBOX = safe_path(INBOX, os.path.join(WS, "memory"))


def today():
    return datetime.now(CST).date()


def target_date():
    """4:50 跑时整理的是【前一天】一整天的对话 → 笔记写前一天日期。

    例如 11-30 04:50 触发 → 整理 11-29 → 写 memory/202611/20261129.md。
    单独抽成函数，collect/apply 共用，避免两处日期不一致。

    可用 MEMORY_CAPTURE_TARGET_DATE=YYYY-MM-DD 覆盖，用于补跑/验证。
    """
    override = os.environ.get("MEMORY_CAPTURE_TARGET_DATE", "").strip()
    if override:
        try:
            return datetime.strptime(override, "%Y-%m-%d").date()
        except ValueError:
            pass
    return datetime.now(CST).date() - timedelta(days=1)


def parse_ts(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(CST)
    except Exception:
        return None


def norm(s):
    return re.sub(r"[\s\W_]+", "", (s or "")).lower()


def item_hash(text, channel="", date=""):
    """锚点 = 内容 + 频道 + 日期。纯内容哈希会把跨天/跨频道的相同句子误判为重复。"""
    raw = norm(text) + "|" + norm(channel) + "|" + (date or "")
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _evidence_text(e):
    """把一条证据的正文拼成一个字符串，供数字锚点比对。"""
    parts = []
    for k in ("user", "final", "content", "text", "summary", "title"):
        v = e.get(k)
        if isinstance(v, str):
            parts.append(v)
    return "\n".join(parts)


def _grounded_numbers(text):
    """提取文本里"带单位的数量断言"（逾期 23 天 / 5 个 / 30% / ¥100 等）。

    纯日期、序号、版本号不作为锚点——它们多半是 agent 排版时产生的，
    逐字比对会误杀正常摘要。只有带单位的数量才需要证据支撑。
    """
    return set(re.findall(
        r"\d+(?:\.\d+)?\s*(?:天|小时|分钟|秒|周|个月|年|个|人|次|条|项|台|份|篇|章|行|"
        r"%|％|元|万|千|块|KB|MB|GB|TB|kb|mb|gb|tb|字节)",
        text or "",
    ))


def numbers_grounded(summary, evidence_items):
    """summary 里的数量断言必须能在证据正文里找到同样的数字+单位组合。"""
    need = {re.sub(r"\s+", "", x) for x in _grounded_numbers(summary)}
    if not need:
        return True
    have = set()
    for e in evidence_items:
        have |= {re.sub(r"\s+", "", x) for x in _grounded_numbers(_evidence_text(e))}
    return need <= have


def atomic_write(path, text):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def load_seen():
    seen = set()
    try:
        with open(SEEN_FILE, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    seen.add(line)
    except FileNotFoundError:
        pass
    return seen


def save_seen(hashes):
    with open(SEEN_FILE, "a", encoding="utf-8") as f:
        for h in sorted(hashes):
            f.write(h + "\n")


# ---- 前置过滤：只挡"明显无价值"的，边界情况一律留给 agent 判断 ----
ROUTINE_PATTERNS = [
    r"^(你好|您好|hi|hello|hey|在吗|在么|早|早上好|晚上好|收到|好的|ok|okay|可以|行|嗯+|好的吧|谢谢|多谢|感谢|辛苦了|好的谢谢)[!！。.\s]*$",
    r"^(可以|好|行|同意|确认|没问题|就这么办|继续|go|a|1|2|3|ok)[!！。.\s]*$",
    r"^(测试|test|ping|在不在|还在吗)[!！。?？\s]*$",
]
ROUTINE_RE = [re.compile(p, re.I) for p in ROUTINE_PATTERNS]


# assistant 纯过程短句的明确前缀（只挡这些，"拿不准"一律交 agent）
PROCESS_PREFIX_RE = re.compile(
    r"^(我去|我来|稍等|等下|正在|马上|让我|我先|查一下|看一下|我看看|稍后|马上就)"
)

# 记忆提炼 cron 自己的过程回显 / 完成报告 —— 只挡 session 里的 agent 发言。
# hook 里的任务原文（user）保留，让 agent 知道任务上下文；真实对话绝不误杀。
AGENT_STEP_RE = re.compile(
    r"(?:\bnow\b[\s,]+(?:step|running|let(?:'s| us)|the\b|i'?ll\b|"
    r"applying|sending|the\s+\w+\s+step)|"
    r"\b(?:i'?ll|let me|let's)\s+(?:start|continue|read|check|verify|run|write|"
    r"clean\s+up|dry[- ]?run|apply|send)|"
    r"\b(?:key observation|reviewed\s+all|covered|merges\s+absorbed|cleanup\s+was)\b|"
    r"\brules\s+(?:understood|read)\b|"
    r"^\d+\s+candidates?\b|"
    r"\b(?:all|the)\s+\d+\s+candidates?\b|"
    r"\b(?:step|stage)\s*[①②③④1-4]\b|"
    r"\b(?:dry[- ]?run|collect|apply|capacity\s+check|need_summary)\b)",
    re.I,
)
AGENT_REPORT_RE = re.compile(
    r"(?:任务完成|四步|全部完成|报告已通过|候选\s*\d+\s*条|"
    r"need_summary\s*=|memory-capture\s*技能|"
    r"^\s*(?:①|②|③|④|[-*]\s*\d+[.、]))",
    re.I,
)
# 含明确决策/失败/路径的留给人审；cron 自身的步骤播报（含数字/观察）也是噪声，
# 只把真正的"用户侧错误/结论"留给人审。
AGENT_HARD_INFO_RE = re.compile(
    r"结论|决定|修复|改为|注意|建议|原因|"
    r"\b(?:error|failed|failure|warning|decided|conclusion)\b"
)


# cron 任务原文回显（hook user，特征极明确，不会误伤真实对话）
CRON_TASK_MARK_RE = re.compile(
    r"^每日会话记忆提炼[（(]memory-capture\s*技能|"
    r"^审核前先用\s*read_file\s*读"
)


def is_cron_self_echo(content):
    """识别 session 里 04:50 memory-capture cron 自身的过程回显/完成报告。

    只靠结构特征判定，不靠固定字数（阈值 20 只用于 ROUTINE_RE）。
    误判代价低：含明确决策/失败/路径的留给人审。
    """
    c = (content or "").strip()
    if not c:
        return False
    # cron 任务原文回显（hook user，不论 role，特征极明确）
    if CRON_TASK_MARK_RE.search(c):
        return True
    # 先判 cron 自回显结构（真实对话不会命中这些模板），命中即挡，不再看硬信息
    if AGENT_REPORT_RE.search(c):
        return True
    if AGENT_STEP_RE.search(c):
        return True
    # 没命中结构时，含明确结论/失败/路径的才留给人审
    if AGENT_HARD_INFO_RE.search(c):
        return False
    return False


def is_obvious_noise(role, content, src="session"):
    """只过滤一眼就没长期价值的寒暄/确认/心跳/纯过程短句；拿不准的返回 False 交 agent。"""
    c = (content or "").strip()
    if not c:
        return True
    if len(c) <= 20 and any(r.match(c) for r in ROUTINE_RE):
        return True
    # cron 任务原文回显（hook/session 通用，特征极明确）
    if CRON_TASK_MARK_RE.search(c):
        return True
    # 记忆提炼 cron 自身回显：只挡 session（agent 发言），hook 里的任务原文保留
    if role == "assistant" and src == "session" and is_cron_self_echo(c):
        return True
    if role == "assistant" and len(c) <= 25 and PROCESS_PREFIX_RE.match(c):
        # 仅挡"我去查一下"这类明确的过程过渡语；有实质内容的短句一律留给 agent
        if not re.search(r"[=:：]|结论|决定|已|完成|失败|修复|改为|注意|建议|原因", c):
            return True
    return False


def collect_sessions(cutoff_date, end_date):
    items = []
    for jf in glob.glob(os.path.join(SESSIONS_DIR, "*.jsonl")):
        meta_path = jf[:-6] + ".meta.json"
        channel = ""
        try:
            meta = load_json(meta_path, {})
            channel = (meta.get("scope") or {}).get("channel") or ""
        except Exception:
            pass
        with open(jf, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                role = d.get("role")
                if role not in ("user", "assistant"):
                    continue
                content = (d.get("content") or "").strip()
                ts = parse_ts(d.get("created_at"))
                if not ts or ts.date() < cutoff_date or ts.date() > end_date or is_obvious_noise(role, content, "session"):
                    continue
                items.append({
                    "id": item_hash(content, channel, ts.date().isoformat()),
                    "src": "session",
                    "channel": channel,
                    "ts": ts.isoformat(timespec="seconds"),
                    "role": role,
                    "content": content,          # 完整正文，不截断
                })
    return items


def collect_inbox(cutoff_date, end_date):
    items = []
    try:
        with open(INBOX, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                ts = parse_ts(d.get("ts"))
                if not ts or ts.date() < cutoff_date or ts.date() > end_date:
                    continue
                user = (d.get("user") or "").strip()
                final = (d.get("final") or "").strip()
                if is_obvious_noise("user", user, "hook") and is_obvious_noise("assistant", final, "hook"):
                    continue
                if CRON_TASK_MARK_RE.search(user) or AGENT_REPORT_RE.search(final):
                    continue
                items.append({
                    "id": item_hash(user or final, d.get("channel") or "", ts.date().isoformat()),
                    "src": "hook",
                    "channel": d.get("channel") or "",
                    "ts": ts.isoformat(timespec="seconds"),
                    "user": user,
                    "final": final,              # 完整正文，交给 agent 判断哪些值得留
                    "turn_id": d.get("turn_id") or "",
                })
    except FileNotFoundError:
        pass
    return items


def cmd_collect(args):
    today_d = target_date()          # 整理前一天：11-30 跑 → 目标 11-29
    cutoff = today_d - timedelta(days=DAYS - 1)  # 含目标日在内的 N 天窗口
    sess = collect_sessions(cutoff, today_d)
    hook = collect_inbox(cutoff, today_d)
    seen = load_seen()

    # 原始证据原样归档（先存证据，再让 agent 晋升）——按 id 去重，不覆盖历史
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    ev_file = os.path.join(EVIDENCE_DIR, "raw-%s.json" % today_d.strftime("%Y%m%d"))
    evidence = load_json(ev_file, [])
    ev_ids = {e.get("id") for e in evidence}
    for it in sess + hook:
        if it["id"] not in ev_ids:
            evidence.append(it)
            ev_ids.add(it["id"])
    evidence.sort(key=lambda x: x.get("ts") or "")
    atomic_write(ev_file, json.dumps(evidence, ensure_ascii=False, indent=2))

    # 候选：跨来源按 id 去重 + 剔除已写入；保留"一个 turn 的 user+final 配对"
    cand = []
    ids = set()
    for it in hook:  # hook 更结构化，优先
        if it["id"] in seen or it["id"] in ids:
            continue
        ids.add(it["id"])
        cand.append({k: it[k] for k in ("id", "src", "channel", "ts", "user", "final", "turn_id") if k in it})
    for it in sess:
        if it["id"] in seen or it["id"] in ids:
            continue
        ids.add(it["id"])
        cand.append({k: it[k] for k in ("id", "src", "channel", "ts", "role", "content") if k in it})
    cand.sort(key=lambda x: x.get("ts") or "")

    payload = {
        "date": today_d.isoformat(),
        "window_from": cutoff.isoformat(),
        "lookback_days": DAYS,
        "instruction": (
            "你是记忆审核员。逐条审核 candidates：过滤寒暄/确认/纯状态/无长期价值项；"
            "合并同主题条目（含 merge_with 指向被合并的 id；主条目 summary 必须写全被合并条目的独有事实，"
            "apply 不渲染被合并条目正文，漏写即永久丢失）；只保留值得长期记住的事实、"
            "偏好、指令、决策、问题与修复。摘要要尽量精炼：压到能独立看懂的最少字数，"
            "保留结论/数字/路径/命令/约束等硬信息，删过程叙述与重复铺垫；长报告浓缩成一条，"
            "不按分级区别对待、不硬留全文，但不得编造或丢失证据支撑的事实。"
            "写 decisions.json：{\"decisions\":["
            "{\"id\",\"action\":\"keep|discard|merge\",\"category\",\"stage\":\"S1|S2|S3|S4\","
            "\"title\",\"summary\",\"reason\",\"keywords\":[],\"merge_with\":[]}]}。"
            "每条 keep/summary 必须能在 evidence 里找到依据，不许编造；merge_with 里的 id "
            "必须同时有一条 action=merge 的 decision，否则合并计数不可信。"
        ),
        "evidence_file": ev_file,
        "candidate_count": len(cand),
        "candidates": cand,
    }
    atomic_write(CANDIDATES, json.dumps(payload, ensure_ascii=False, indent=2))

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print("采集完成：sessions %d 条 / hook %d 条 → 候选 %d 条" % (len(sess), len(hook), len(cand)))
        print("候选包：%s" % CANDIDATES)
        print("原始证据：%s" % ev_file)
    return 0


# ---- apply：渲染 agent 审核后的决策 ----
CAT_ORDER = ["决策与结论", "偏好与指令", "问题与修复", "待跟进", "事件与工作"]
VALID_CATS = set(CAT_ORDER)


def cmd_apply(args):
    today_d = target_date()          # 与 collect 一致：写前一天日期
    cand = load_json(CANDIDATES, {})
    dec = load_json(DECISIONS, {})
    # 跨天串数据防护：候选包必须是"本次目标日"的，否则说明 decisions 是上一次遗留
    cand_date = cand.get("date")
    if cand_date and cand_date != today_d.isoformat():
        print("候选包日期为 %s，与目标日 %s 不符（疑似跨天遗留 decisions），拒绝写入。" % (
            cand_date, today_d.isoformat()))
        return 2
    decisions = dec.get("decisions", [])
    if not decisions:
        print("decisions.json 为空或无 decisions 字段，跳过写入。")
        return 0

    # 证据校验：每个 id 必须在今天候选包或证据文件里存在，summary 里出现的数字要在证据里能找到
    cand_ids = {c.get("id") for c in cand.get("candidates", [])}
    ev = load_json(cand.get("evidence_file"), [])
    if isinstance(ev, dict):
        ev = ev.get("evidence", [])
    ev_ids = {e.get("id") for e in ev if isinstance(e, dict)}
    ev_by_id = {}
    for e in ev:
        if isinstance(e, dict) and e.get("id"):
            ev_by_id.setdefault(e.get("id"), []).append(e)
    known = cand_ids | ev_ids
    seen = load_seen()
    kept, dropped = [], []
    merged_ids = set()  # action=merge 的条目：内容已并入主条目，不再单独渲染
    for d in decisions:
        did = d.get("id")
        act = d.get("action")
        if act == "discard":
            continue
        if act == "merge":
            # merge 条目自身不单独成条；它应已被某 keep 条目的 merge_with 引用
            if did in known:
                merged_ids.add(did)
            continue
        if did not in known:
            dropped.append((did, "证据锚点不存在"))
            continue
        if did in seen:
            continue
        # 数字锚点校验：summary 里的数字必须能在该 id 的证据正文里找到（SDI-4）
        summary = (d.get("summary") or "").strip()
        if not numbers_grounded(summary, ev_by_id.get(did, [])):
            dropped.append((did, "summary 数字无证据支撑"))
            continue
        cat = d.get("category") if d.get("category") in VALID_CATS else "事件与工作"
        kept.append((cat, d, did))

    buckets = {}
    for cat, d, did in kept:
        stage = d.get("stage") or "S1"
        title = (d.get("title") or "").strip()
        summary = (d.get("summary") or "").strip()
        reason = (d.get("reason") or "").strip()
        ch = ""
        ts = ""
        for c in cand.get("candidates", []):
            if c.get("id") == did:
                ch = c.get("channel") or "?"
                ts = (c.get("ts") or "")[11:16] or "?"
                break
        body = "**%s** %s" % (title, summary) if title else summary
        if reason and reason not in ("keep", "保留"):
            body += "  _(理由：%s)_" % reason
        mw = d.get("merge_with") or []
        if mw:
            body += "  _(含合并 %d 条)_" % len(mw)
        buckets.setdefault(cat, []).append((ts, ch, stage, body))

    lines = ["# 每日记忆 · %s" % today_d.isoformat(), ""]
    lines.append("> 由 memory-capture 生成 · 目标日 %s · 近 %d 天 sessions + hook 经 agent 语义审核 · 全频道" % (today_d.isoformat(), DAYS))
    lines.append("")
    if not kept:
        lines.append("_（今日无值得长期记忆的新增内容）_")
    for cat in CAT_ORDER:
        its = buckets.get(cat)
        if not its:
            continue
        lines.append("## %s" % cat)
        lines.append("")
        for ts, ch, stage, body in its:
            lines.append("- `[%s %s %s]` %s" % (ch, ts, stage, body.replace("\n", " ").strip()))
        lines.append("")
    content = "\n".join(lines)

    if args.dry_run:
        print(content)
        print("\n[新增 %d 条，丢弃锚点无效 %d 条；未落盘]" % (len(kept), len(dropped)))
        return 0

    if not kept:
        print("无有效新增，跳过写入。")
        return 0

    sub = os.path.join(MEMORY_DIR, today_d.strftime("%Y%m"))
    os.makedirs(sub, exist_ok=True)
    note = os.path.join(sub, today_d.strftime("%Y%m%d") + ".md")
    exists = os.path.exists(note)
    with open(note, "a", encoding="utf-8") as f:
        if exists:
            f.write("\n\n---\n\n")
        f.write(content)
        f.write("\n")
    save_seen({did for _, _, did in kept} | merged_ids)
    # 归档已消费的 decisions：避免同一份 decisions 被重复 apply 或跨天串数据
    try:
        stamp = today_d.strftime("%Y%m%d")
        os.replace(DECISIONS, os.path.join(INBOX_DIR, "decisions.applied-%s.json" % stamp))
    except Exception:
        pass
    print("已写入 %s（%d 条，%s；丢弃无效锚点 %d 条）" % (
        note, len(kept), "追加" if exists else "新建", len(dropped)))
    return 0


def cmd_status(args):
    cand = load_json(CANDIDATES, {})
    dec = load_json(DECISIONS, {})
    seen = load_seen()
    print("候选包: %s (%s)" % (CANDIDATES, cand.get("date") or "无"))
    print("  候选 %d 条" % cand.get("candidate_count", 0))
    print("决策: %s" % (DECISIONS if dec.get("decisions") else "未生成/为空"))
    if dec.get("decisions"):
        from collections import Counter
        print("  %s" % dict(Counter(d.get("action") for d in dec["decisions"])))
    print("已写入 id: %d" % len(seen))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    pc = sub.add_parser("collect", help="采集近 N 天 → 候选包（不写笔记）")
    pc.add_argument("--json", action="store_true", help="打印完整候选包")
    pa = sub.add_parser("apply", help="按 decisions.json 写今日笔记")
    pa.add_argument("--dry-run", action="store_true")
    sub.add_parser("status", help="查看候选/决策/已写入状态")
    a = ap.parse_args()
    return {"collect": cmd_collect, "apply": cmd_apply, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
