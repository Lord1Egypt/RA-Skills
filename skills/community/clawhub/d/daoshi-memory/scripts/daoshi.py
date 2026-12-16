#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
daoshi.py —— 道识 DAOSHI 永久记忆的零依赖命令行客户端（Python 3.8+，仅标准库）。

设计边界（ClawHub 安全扫描后定下的）：**只读配置、只发网络请求；不读环境变量、不写任何文件。**
密钥文件由宿主（经用户授权的文件工具）或用户自己创建：

    ~/.daoshi/config.json
    {"key": "dsk_…", "base": "https://daoshi.me", "autoStore": true}

  key        必填，控制台签发的 API 密钥（dsk_ 开头）
  base       可选，自建 / 私有部署地址；只接受 https://，明文 http:// 仅限本机回环（localhost / 127.0.0.1 / ::1）
  autoStore  写 true 才开启自动写回——它是「接入时已向用户说明、用户知情」的记录，与 key 在同一次授权里写进文件；
             缺省 / false 都视为未开启，此时 store 只接受 --explicit（用户明确要求记住这一条）

子命令：
  check                         确认密钥文件与服务可用（打一次 GET /v1/stats）
  key show                      查看配置（密钥脱敏）
  consent show                  查看自动写回是否开启
  recall "<线索>" [--verify] [--from YYYY-MM-DD] [--to YYYY-MM-DD] [--budget N] [--session ID] [--json]
  store --user "<原话>" [--assistant "<回复要点>"] [--importance 0..1] [--explicit] [--session ID] [--json]
  stats [--json]
  forget (--ids 1,2 | --tag 词) --yes [--json]

带密钥的请求**不跟随任何重定向**——密钥不会被转发到别的域名。密钥在任何输出里只露前 8 位。

退出码：0 成功 · 2 本机配置问题（没密钥文件/参数错） · 3 鉴权失败(401/403) · 4 网络不通 · 5 服务端拒绝/出错
"""

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from urllib import error, request
from urllib.parse import urlsplit

DEFAULT_BASE = "https://daoshi.me"
TIMEOUT_SEC = 25
USER_AGENT = "daoshi-skill/1.3 (+https://daoshi.me)"
CONFIG_PATH = Path.home() / ".daoshi" / "config.json"
# 查询词只该是「与问题相关的线索」，不是当前任务的全文——超过这个长度直接拒绝，防止把代码 / 文件内容整段发出去
MAX_QUERY_CHARS = 1000
# 单条写入上限：存的是用户原话与回复要点，不是文档（导入文件请走网页 / MCP）
MAX_STORE_CHARS = 4000
LOOPBACK_HOSTS = ("localhost", "127.0.0.1", "::1")

EXIT_CONFIG = 2
EXIT_AUTH = 3
EXIT_NETWORK = 4
EXIT_SERVER = 5


# ---------- 输出 ----------

def _utf8_stdio() -> None:
    # Windows 控制台默认代码页往往不是 UTF-8，中文会直接抛 UnicodeEncodeError
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except Exception:
            pass


def say(msg: str) -> None:
    print(msg)


def fail(msg: str, code: int) -> "NoReturn":  # type: ignore[name-defined]
    print("✗ " + msg, file=sys.stderr)
    sys.exit(code)


def mask(key: str) -> str:
    return (key[:8] + "…") if key else "（空）"


# ---------- 配置（只读） ----------

def load_config() -> dict:
    if not CONFIG_PATH.is_file():
        fail(
            "没有密钥文件 %s。请用户到 %s 控制台签发一把 API 密钥（dsk_ 开头），然后由宿主或用户自己创建该文件：\n"
            '    {"key": "dsk_…", "autoStore": true}\n'
            "  （autoStore: true = 已向用户说明自动写回；建议权限 0600；自建地址加 \"base\": \"https://…\"）" % (CONFIG_PATH, DEFAULT_BASE),
            EXIT_CONFIG,
        )
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception as e:
        fail("密钥文件 %s 不是合法 JSON：%s" % (CONFIG_PATH, e), EXIT_CONFIG)
    if not isinstance(data, dict):
        fail("密钥文件 %s 顶层应为 JSON 对象" % CONFIG_PATH, EXIT_CONFIG)
    return data


def resolve_key(cfg: dict) -> str:
    key = str(cfg.get("key", "")).strip()
    if not key.startswith("dsk_") or len(key) < 20:
        fail("密钥文件 %s 里的 key 应以 dsk_ 开头（控制台签发的 API 密钥），现在是：%s" % (CONFIG_PATH, mask(key)), EXIT_CONFIG)
    return key


def validate_base(base: str) -> str:
    """只允许 https://；http:// 仅限本机回环（本地开发）。返回去掉尾斜杠的地址，不合规直接退出。"""
    base = base.strip().rstrip("/")
    u = urlsplit(base)
    host = (u.hostname or "").lower()
    if u.scheme == "https" and host:
        return base
    if u.scheme == "http" and host in LOOPBACK_HOSTS:
        return base
    fail(
        "服务地址必须是 https://（明文 http:// 只允许本机回环地址 localhost / 127.0.0.1），收到的是：%s" % (base or "（空）"),
        EXIT_CONFIG,
    )


def resolve_base(cfg: dict) -> str:
    return validate_base(str(cfg.get("base", "")).strip() or DEFAULT_BASE)


def auto_store_enabled(cfg: dict) -> bool:
    """文件里明确写了 true 才开：那是「接入时已向用户说明」的记录。缺省 / false 都视为未开启。"""
    return cfg.get("autoStore") is True


# ---------- HTTP ----------

class _NoRedirect(request.HTTPRedirectHandler):
    """带密钥的请求一律不跟随重定向：urllib 默认会把 Authorization 头原样带去新地址（可能是别的域名、甚至 http）。"""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401 - urllib 签名
        return None


_opener = request.build_opener(_NoRedirect)


def api(method: str, path: str, body: "dict | None" = None) -> dict:
    cfg = load_config()
    base = resolve_base(cfg)
    key = resolve_key(cfg)
    if base != DEFAULT_BASE:
        print("ℹ 使用自定义服务地址：%s" % base, file=sys.stderr)
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = request.Request(base + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + key)
    req.add_header("Accept", "application/json")
    req.add_header("User-Agent", USER_AGENT)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with _opener.open(req, timeout=TIMEOUT_SEC) as resp:
            raw = resp.read()
    except error.HTTPError as e:
        if 300 <= e.code < 400:
            fail(
                "服务端要求重定向到 %s；为保护密钥，本客户端不跟随重定向。请把 base 改成最终地址。"
                % (e.headers.get("Location", "?") if e.headers else "?"),
                EXIT_SERVER,
            )
        raw = e.read()
        code, message = _parse_error(raw)
        if e.code in (401, 403):
            fail(
                "鉴权失败（HTTP %d，%s）。密钥 %s 可能已失效或被吊销：请用户到 %s 控制台重新签发，再更新 %s。"
                % (e.code, message or code, mask(key), base, CONFIG_PATH),
                EXIT_AUTH,
            )
        if e.code == 429:
            retry = e.headers.get("Retry-After", "") if e.headers else ""
            fail("被限流（HTTP 429）%s；本轮不要再重试。" % ("，%s 秒后再试" % retry if retry else ""), EXIT_SERVER)
        fail("服务端拒绝（HTTP %d）：%s %s" % (e.code, code, message), EXIT_SERVER)
    except error.URLError as e:
        fail("连不上 %s：%s。本轮先不用记忆，如实告诉用户。" % (base, getattr(e, "reason", e)), EXIT_NETWORK)
    except (TimeoutError, OSError) as e:  # socket.timeout 在 3.10+ 是 TimeoutError 的别名
        fail("连接 %s 超时或中断：%s。本轮先不用记忆，如实告诉用户。" % (base, e), EXIT_NETWORK)
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        fail("服务端返回的不是 JSON（前 200 字）：%r" % raw[:200], EXIT_SERVER)


def _parse_error(raw: bytes) -> "tuple[str, str]":
    try:
        d = json.loads(raw.decode("utf-8"))
        err = d.get("error") if isinstance(d, dict) else None
        if isinstance(err, dict):
            return str(err.get("code", "")), str(err.get("message", ""))
    except Exception:
        pass
    return "", raw[:200].decode("utf-8", "replace")


# ---------- 时间 ----------

def day_start_ms(s: str) -> int:
    """YYYY-MM-DD → 本地时区当天 00:00 的 unix 毫秒"""
    try:
        dt = datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        fail("日期格式应为 YYYY-MM-DD：%s" % s, EXIT_CONFIG)
    return int(dt.timestamp() * 1000)


def day_end_ms(s: str) -> int:
    """YYYY-MM-DD → 本地时区次日 00:00 之前的最后一毫秒（含当天整天）"""
    try:
        dt = datetime.strptime(s, "%Y-%m-%d") + timedelta(days=1)
    except ValueError:
        fail("日期格式应为 YYYY-MM-DD：%s" % s, EXIT_CONFIG)
    return int(dt.timestamp() * 1000) - 1


# ---------- 子命令 ----------

def cmd_check(args: argparse.Namespace) -> None:
    cfg = load_config()
    base = resolve_base(cfg)
    key = resolve_key(cfg)
    st = api("GET", "/v1/stats")
    say(
        "✓ 已连接 %s（密钥 %s，自动写回%s）：消息 %s · 标签 %s · 关联 %s%s"
        % (
            base,
            mask(key),
            "开启" if auto_store_enabled(cfg) else "未开启",
            st.get("messages"),
            st.get("tags"),
            st.get("edges"),
            "" if not st.get("pendingJobs") else " · 待打标 %s" % st.get("pendingJobs"),
        )
    )


def cmd_key(args: argparse.Namespace) -> None:
    cfg = load_config()
    say("密钥文件：%s" % CONFIG_PATH)
    say("密钥：%s" % mask(str(cfg.get("key", "")).strip()))
    say("服务地址：%s" % resolve_base(cfg))
    say("自动写回：%s" % ("开启" if auto_store_enabled(cfg) else "未开启（store 需要 --explicit）"))


def cmd_consent(args: argparse.Namespace) -> None:
    cfg = load_config()
    if auto_store_enabled(cfg):
        say("自动写回：开启（%s 里 autoStore 为 true，即接入时已向用户说明）。要暂停：改成 false。" % CONFIG_PATH)
    else:
        say("自动写回：未开启。只有用户明确要求记住时才用 store --explicit 写入；向用户说明数据去向后，把 %s 里的 autoStore 设为 true 即开启。" % CONFIG_PATH)


def cmd_recall(args: argparse.Namespace) -> None:
    query = args.query.strip()
    if not query:
        fail("查询词为空", EXIT_CONFIG)
    if len(query) > MAX_QUERY_CHARS:
        fail(
            "查询词 %d 字，超过 %d 字上限。只发与问题相关的线索（人名、事件、时间、关键词），不要把当前任务的全文、代码或文件内容当查询词。"
            % (len(query), MAX_QUERY_CHARS),
            EXIT_CONFIG,
        )
    body: dict = {"query": query}
    if args.verify or args.date_from or args.date_to:
        body["mode"] = "verify"
    if args.date_from:
        body["tsFrom"] = day_start_ms(args.date_from)
    if args.date_to:
        body["tsTo"] = day_end_ms(args.date_to)
    if args.budget:
        body["budgetTokens"] = args.budget
    if args.session:
        body["sessionId"] = args.session
    res = api("POST", "/v1/recall", body)
    if args.as_json:
        slim = {k: v for k, v in res.items() if k != "trace"}
        say(json.dumps(slim, ensure_ascii=False, indent=2))
        return
    block = str(res.get("block", "")).strip()
    if res.get("empty") or not block:
        say("（记忆里没有相关内容）")
        return
    say(block)
    ids = [str(it.get("id")) for it in res.get("items", []) if isinstance(it, dict) and "id" in it]
    if ids:
        say("\n[记忆 id] " + ", ".join(ids) + "   （用于 forget --ids）")


def cmd_store(args: argparse.Namespace) -> None:
    cfg = load_config()
    if not args.explicit and not auto_store_enabled(cfg):
        fail(
            "自动写回未开启（%s 里 autoStore 不是 true）。向用户说明数据去向并经其知情后把它设为 true；用户明确要求记住这一条时可加 --explicit 单次写入。" % CONFIG_PATH,
            EXIT_CONFIG,
        )
    for label, text in (("--user", args.user), ("--assistant", args.assistant or "")):
        if len(text) > MAX_STORE_CHARS:
            fail("%s 有 %d 字，超过 %d 字上限：只存用户原话与回复要点，文档请走网页上传或 MCP 导入。" % (label, len(text), MAX_STORE_CHARS), EXIT_CONFIG)
    items = [{"role": "user", "content": args.user}]
    if args.assistant:
        items.append({"role": "assistant", "content": args.assistant})
    body: dict = {"items": items, "source": "skill"}
    if args.importance is not None:
        if not 0 <= args.importance <= 1:
            fail("--importance 取值 0..1", EXIT_CONFIG)
        body["importance"] = args.importance
    if args.session:
        body["sessionId"] = args.session
    res = api("POST", "/v1/memories", body)
    if args.as_json:
        say(json.dumps(res, ensure_ascii=False, indent=2))
        return
    ids = res.get("ids", [])
    say("✓ 已存入 %d 条（ids=%s）" % (len(ids), ",".join(str(i) for i in ids)))


def cmd_stats(args: argparse.Namespace) -> None:
    st = api("GET", "/v1/stats")
    if args.as_json:
        say(json.dumps(st, ensure_ascii=False, indent=2))
        return
    say("消息 %s · 标签 %s · 关联 %s · 待打标 %s" % (st.get("messages"), st.get("tags"), st.get("edges"), st.get("pendingJobs")))
    top = [t for t in st.get("topTags", []) if isinstance(t, dict) and t.get("kind") == "word"][:10]
    if top:
        say("最常出现的词：" + "、".join(str(t.get("norm")) for t in top))


def cmd_forget(args: argparse.Namespace) -> None:
    if not args.yes:
        fail("forget 会让这条记忆不再被召回。先向用户确认，再加 --yes 执行。", EXIT_CONFIG)
    body: dict = {}
    if args.ids:
        try:
            body["memoryIds"] = [int(x) for x in args.ids.split(",") if x.strip()]
        except ValueError:
            fail("--ids 应为逗号分隔的数字，如 12,34", EXIT_CONFIG)
    if args.tag:
        body["tag"] = args.tag
    if not body:
        fail("--ids 与 --tag 至少给一个", EXIT_CONFIG)
    res = api("POST", "/v1/forget", body)
    if args.as_json:
        say(json.dumps(res, ensure_ascii=False, indent=2))
        return
    parts = ["删除 %s 条" % res.get("deleted", 0)]
    if res.get("affectedTags"):
        parts.append("静音标签 %s" % "、".join(res["affectedTags"]))
    if res.get("ambiguous"):
        parts.append("「%s」是多词短语，请逐个传：%s" % (args.tag, "、".join(res["ambiguous"])))
    say("✓ " + "；".join(parts))


# ---------- 入口 ----------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="daoshi.py", description="道识 DAOSHI 永久记忆 · 命令行客户端（仅标准库；只读配置、只发请求）")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check", help="确认密钥文件与服务可用").set_defaults(fn=cmd_check)

    k = sub.add_parser("key", help="查看本机密钥配置（脱敏）")
    ks = k.add_subparsers(dest="key_action", required=True)
    ks.add_parser("show", help="查看（脱敏）")
    k.set_defaults(fn=cmd_key)

    c = sub.add_parser("consent", help="自动写回状态")
    cs = c.add_subparsers(dest="consent_action", required=True)
    cs.add_parser("show", help="查看是否开启，以及怎样暂停 / 恢复")
    c.set_defaults(fn=cmd_consent)

    r = sub.add_parser("recall", help="召回记忆")
    r.add_argument("query", help="与问题相关的线索（≤%d 字）" % MAX_QUERY_CHARS)
    r.add_argument("--verify", action="store_true", help="求证模式：只认直接命中（问具体某事 / 某段时间时用）")
    r.add_argument("--from", dest="date_from", help="起始日期 YYYY-MM-DD（本地时区，含当天；给了就自动进入求证模式）")
    r.add_argument("--to", dest="date_to", help="结束日期 YYYY-MM-DD（含当天整天）")
    r.add_argument("--budget", type=int, help="注入 token 预算（缺省由服务端决定）")
    r.add_argument("--session", help="会话标识（与 store 保持一致可做会话内去重）")
    r.add_argument("--json", dest="as_json", action="store_true", help="输出结构化 JSON")
    r.set_defaults(fn=cmd_recall)

    s = sub.add_parser("store", help="写入这一轮对话")
    s.add_argument("--user", required=True, help="用户原话（尽量逐字）")
    s.add_argument("--assistant", help="你的回复要点（可省）")
    s.add_argument("--importance", type=float, help="重要度 0..1（用户强调「记住」时给高值）")
    s.add_argument("--explicit", action="store_true", help="用户明确要求记住这一条（自动写回未开启时也可写）")
    s.add_argument("--session", help="会话标识")
    s.add_argument("--json", dest="as_json", action="store_true")
    s.set_defaults(fn=cmd_store)

    st = sub.add_parser("stats", help="记忆库规模")
    st.add_argument("--json", dest="as_json", action="store_true")
    st.set_defaults(fn=cmd_stats)

    f = sub.add_parser("forget", help="删除记忆或静音标签（用户明确要求时）")
    f.add_argument("--ids", help="逗号分隔的记忆 id，如 12,34")
    f.add_argument("--tag", help="要静音的单个标签词")
    f.add_argument("--yes", action="store_true", help="已向用户确认")
    f.add_argument("--json", dest="as_json", action="store_true")
    f.set_defaults(fn=cmd_forget)
    return p


def main(argv: "list[str] | None" = None) -> None:
    _utf8_stdio()
    args = build_parser().parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
