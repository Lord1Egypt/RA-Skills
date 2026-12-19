#!/usr/bin/env python3
"""一眼问 / decide：一次问一批视频几个问题（是/否、打分、几选一），模型带声音看每条视频的开头 120 秒作答。

POST https://linkdigest.dev/api/v1/decide，再用 GET /api/v1/decide/<decide_id>?wait=20 取结果。
只用 Python 标准库。需要环境变量 LINKDIGEST_API_KEY（ld_live_ 开头）。
每次调用每条链接 1 积分（问 1 个问题和问 10 个一样）；抓不到的链接不扣。

  python3 decide.py --check                                   # 0 积分：Key 能不能用、还剩多少积分
  python3 decide.py --preset screen --file links.txt          # 对标筛选的 5 个问题
  python3 decide.py --preset screen --file links.txt --keep face=yes,subs=yes --sort hook
  python3 decide.py --questions my_questions.json <链接1> <链接2>
"""
import argparse
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request

BASE = "https://linkdigest.dev"
KEYS_URL = "https://linkdigest.dev/signin?ref=skill-douyin-video-screening&next=/app/keys"
MAX_LINKS = 50

PRESETS = {
    "screen": [
        {"id": "ad", "type": "yes_no", "text": "这条视频是不是在推广或售卖什么（商品、课程、社群、店铺或付费服务，包括引导私信、进群、点橱窗）？"},
        {"id": "face", "type": "yes_no", "text": "视频里有没有真人露脸出镜？"},
        {"id": "hook", "type": "score", "text": "开头 3 秒的钩子有多强：刷到的人会不会停下来看？", "options": ["1 没有钩子", "2 弱", "3 一般", "4 强", "5 很强"]},
        {"id": "format", "type": "choice", "text": "这条视频主要是哪种形式？", "options": ["观点口播", "操作教程", "工具/产品演示", "清单盘点", "其他"]},
        {"id": "subs", "type": "yes_no", "text": "画面上有没有跟着说话走的逐句字幕？"},
    ],
}


def fail(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


_SSL = {"context": None, "certifi": False}


def _use_certifi():
    """python.org Python on macOS has no CA bundle until Install Certificates.command runs: fall back to certifi.
    Verification is never switched off."""
    if _SSL["certifi"]:
        return False
    try:
        import certifi  # type: ignore
    except ImportError:
        return False
    _SSL["context"] = ssl.create_default_context(cafile=certifi.where())
    _SSL["certifi"] = True
    return True


def call(method, path, key, body=None, timeout=60):
    data = json.dumps(body, ensure_ascii=False).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={
        "Authorization": "Bearer " + key, "Content-Type": "application/json", "User-Agent": "linkdigest-skill-decide/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_SSL["context"]) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="replace")
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"error": raw[:300]}
    except urllib.error.URLError as e:
        cert = isinstance(getattr(e, "reason", None), ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(e)
        if cert and _use_certifi():
            return call(method, path, key, body, timeout)
        hint = ("本机 Python 没有可用的 CA 证书：macOS 上 python.org 版本请运行 /Applications/Python 3.x/Install Certificates.command，"
                "或 pip install certifi。" if cert else "")
        fail(f"连不上 {BASE}：{e.reason}。{hint}")


def links_from(args):
    text = " ".join(args.urls)
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            text += "\n" + f.read()
    found = re.findall(r"https?://[^\s，。；;\"'<>）)]+", text)
    seen, out = set(), []
    for u in found:
        u = u.rstrip(".,!?、")
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out


def cell(a):
    if not isinstance(a, dict) or a.get("refused") or "answer" not in a:
        return "拒答"
    t = a.get("type")
    if t == "yes_no":
        p = a.get("p_yes")
        if p is None:
            return str(a["answer"])
        sure = p if a["answer"] == "yes" else 1 - p
        return f"{'是' if a['answer'] == 'yes' else '否'} {sure:.0%}"
    if t == "score":
        s = a.get("score")
        return f"{a['answer']} · {s:.2f}" if isinstance(s, (int, float)) else str(a["answer"])
    if t == "choice":
        p = (a.get("probabilities") or {}).get(a["answer"])
        return f"{a['answer']} {p:.0%}" if isinstance(p, (int, float)) else str(a["answer"])
    return str(a.get("answer"))


def passes(item, rules):
    ans = item.get("answers") or {}
    for qid, op, val in rules:
        a = ans.get(qid) or {}
        if "answer" not in a:
            return False
        if op == ">=":
            s = a.get("score") if a.get("type") == "score" else a.get("p_yes")
            if not isinstance(s, (int, float)) or s < float(val):
                return False
        elif str(a["answer"]) != val:
            return False
    return True


def sort_key(item, qid):
    a = (item.get("answers") or {}).get(qid) or {}
    v = a.get("score") if a.get("type") == "score" else a.get("p_yes")
    return v if isinstance(v, (int, float)) else -1


def main():
    ap = argparse.ArgumentParser(description="一眼问：批量问视频几个问题（LinkDigest decide）")
    ap.add_argument("urls", nargs="*", help="视频链接（也可以是带链接的整段分享文案）")
    ap.add_argument("--file", help="每行一条链接，或整段分享文案")
    ap.add_argument("--preset", choices=sorted(PRESETS), help="screen = 带货 / 露脸 / 开头钩子 / 内容形式 / 逐句字幕")
    ap.add_argument("--questions", help="问题 JSON 文件：[{id, type: yes_no|score|choice, text, options?}]，至多 10 个")
    ap.add_argument("--keep", help="筛选条件，逗号分隔：face=yes,subs=yes,format=操作教程,hook>=3.8")
    ap.add_argument("--sort", help="按某个问题排序（打分题按期望分，是/否题按 p_yes），从高到低")
    ap.add_argument("--watch", action="store_true", help="一定看视频，不用已有的完整读取结果")
    ap.add_argument("--json", help="把完整返回存到这个文件")
    ap.add_argument("--check", action="store_true", help="只查 Key 和剩余积分（0 积分）")
    args = ap.parse_args()

    key = os.environ.get("LINKDIGEST_API_KEY", "").strip()
    if not key:
        fail(f"没有 LINKDIGEST_API_KEY。请用户在 {KEYS_URL} 生成一个 Key（ld_live_ 开头），再 export LINKDIGEST_API_KEY=...")

    if args.check:
        status, body = call("GET", "/api/v1/usage", key)
        if status == 401:
            fail(f"Key 无效（401）。请用户在 {KEYS_URL} 重新生成。")
        if status != 200:
            fail(f"查询失败 {status}: {body.get('error')}")
        print(f"Key 可用。剩余 {body.get('remaining')} 积分；一眼问每条链接 1 积分。")
        return

    if bool(args.preset) == bool(args.questions):
        fail("请二选一：--preset screen，或 --questions 问题.json")
    if args.questions:
        with open(args.questions, encoding="utf-8") as f:
            questions = json.load(f)
    else:
        questions = PRESETS[args.preset]

    urls = links_from(args)
    if not urls:
        fail("没有找到链接。请用用户给的真实链接，不要自己编链接。")
    if len(urls) > MAX_LINKS:
        fail(f"一次至多 {MAX_LINKS} 条，这里有 {len(urls)} 条：请分批。")

    rules = []
    for part in (args.keep or "").split(","):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^([\w-]+)\s*(>=|=)\s*(.+)$", part)
        if not m:
            fail(f"看不懂筛选条件：{part}（写成 face=yes 或 hook>=3.8）")
        rules.append((m.group(1), m.group(2), m.group(3).strip()))

    body = {"urls": urls, "questions": questions}
    if args.watch:
        body["watch"] = True
    status, res = call("POST", "/api/v1/decide", key, body)
    if status == 401:
        fail(f"Key 无效（401）。请用户在 {KEYS_URL} 重新生成。")
    if status not in (200, 202):
        fail(f"请求被拒 {status}（不扣积分）: {res.get('error')}")
    did = res.get("decide_id")
    print(f"已提交 {len(urls)} 条，decide_id={did}，等结果…", file=sys.stderr)
    t0 = time.time()
    while status == 202 or res.get("status") == "running":
        if time.time() - t0 > 900:
            fail(f"15 分钟还没算完。稍后用 GET {BASE}/api/v1/decide/{did}?wait=20 取（同一个 Key）。")
        status, res = call("GET", f"/api/v1/decide/{did}?wait=20", key, timeout=40)
    if status != 200:
        fail(f"没拿到结果 {status}: {res.get('error')}")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)

    items = res.get("items") or []
    qids = [q["id"] for q in questions]
    print("| # | 链接 | " + " | ".join(qids) + " |")
    print("|---|---|" + "---|" * len(qids))
    for n, it in enumerate(items, 1):
        if not it.get("ok"):
            print(f"| {n} | {it.get('url')} | 没作答（{it.get('error_code')}，不扣积分） |" + " |" * (len(qids) - 1))
            continue
        ans = it.get("answers") or {}
        print(f"| {n} | {it.get('url')} | " + " | ".join(cell(ans.get(q)) for q in qids) + " |")

    if rules or args.sort:
        kept = [it for it in items if it.get("ok") and passes(it, rules)]
        if args.sort:
            kept.sort(key=lambda it: sort_key(it, args.sort), reverse=True)
        print(f"\n筛选后剩 {len(kept)} / {len(items)} 条：")
        for it in kept:
            extra = f"（{args.sort} {cell((it.get('answers') or {}).get(args.sort))}）" if args.sort else ""
            print(f"- {it.get('url')} {extra}".rstrip())

    print(f"作答 {res.get('answered')}/{res.get('links')} 条，扣 {res.get('credits')} 积分，剩 {res.get('credits_left')} 积分。"
          "答案是概率判断，不带原话和时间点；要证据，再完整读筛出来的几条。", file=sys.stderr)


if __name__ == "__main__":
    main()
