#!/usr/bin/env python3
"""K-Prompt catalog helper — stdlib only, read-only.

Reads the public catalog API (no key, no sign-in) and prints compact rows so an
agent does not have to pull the full 4 MB JSON into context.

    python3 scripts/kprompt.py list --free
    python3 scripts/kprompt.py list --category "Skill Set"
    python3 scripts/kprompt.py list --out text_and_image --limit 50
    python3 scripts/kprompt.py search 여행
    python3 scripts/kprompt.py search poster --free
    python3 scripts/kprompt.py show Ppkpl4mxQAikO7i8TdCU
    python3 scripts/kprompt.py content ap-ai-roast-weakness   # free original, plain text
    python3 scripts/kprompt.py index          # markdown snapshot of the whole catalog

Flags: --json (raw, imageUrl stripped) · --limit N · --api BASE
Output columns: id · price · category · output · runnable · title
Exit codes for `content`: 0 body printed · 3 paid/locked · 4 no API body · 2 network error
"""

import argparse
import json
import sys
import urllib.error
import urllib.request

DEFAULT_API = "https://k-prompt.ai.studio/api/v1/prompts"
CONTENT_API = "https://k-prompt.ai.studio/api/v1/content"
WEB = "https://k-prompt.ai.studio/?view=prompts&promptId="
UA = "k-prompt-skill/1.0 (+https://k-prompt.ai.studio)"

CAT_ORDER = ["System Prompt", "Skill Set", "Harness", "Lifestyle", "라이프스타일",
             "IT/개발", "개발", "마케팅/크리에이터", "영업/마케팅", "사무/행정",
             "회계/세무", "서비스업", "소매업", "음식점", "아트 & 디자인", "Other", "기타"]


def cat_key(c):
    c = c or "Other"
    return (CAT_ORDER.index(c) if c in CAT_ORDER else 99, c)


def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.loads(r.read().decode("utf-8"))


def get_content(prompt_id):
    """Original text of a listing: (status, content, message).

    200 -> free body; 403 -> paid or locked (never try to work around it);
    404 -> the body is not served by the API (page only).
    """
    try:
        j = get_json(f"{CONTENT_API}/{prompt_id}")
        return 200, j.get("content") or "", ""
    except urllib.error.HTTPError as e:
        msg = ""
        try:
            msg = json.loads(e.read().decode("utf-8")).get("error", "")
        except Exception:
            pass
        return e.code, "", msg
    except urllib.error.URLError as e:
        return 0, "", str(e)


def strip(p):
    return {k: v for k, v in p.items() if k != "imageUrl"}


def is_free(p):
    return p.get("distributionType") == "FREE" or (not p.get("isForSale") and not p.get("price"))


def price_label(p):
    if is_free(p):
        return "FREE"
    if p.get("price"):
        return "{:,}원".format(p["price"])
    return p.get("distributionType", "?")


def output_type(p):
    return (p.get("executionSpec") or {}).get("outputType") or "text"


def runnable(p):
    if p.get("isExecutionDisabled") or p.get("allowSingleExecution") is False:
        return "no-run"
    return "runnable"


def row(p):
    return "\t".join([
        str(p.get("id", "")),
        price_label(p),
        str(p.get("category") or "-"),
        output_type(p),
        runnable(p),
        " ".join(str(p.get("title", "")).split()),
    ])


def matches(p, terms):
    hay = " ".join([
        str(p.get("title", "")),
        str(p.get("description", "")),
        " ".join(p.get("keywords") or []),
        str(p.get("category", "")),
    ]).lower()
    return all(t.lower() in hay for t in terms)


def apply_filters(rows, a):
    if a.free:
        rows = [p for p in rows if is_free(p)]
    if a.category:
        rows = [p for p in rows if (p.get("category") or "").lower() == a.category.lower()]
    if a.out_type:
        rows = [p for p in rows if output_type(p) == a.out_type]
    return rows


def main():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--api", default=DEFAULT_API)
    common.add_argument("--json", action="store_true", help="print raw JSON (imageUrl stripped)")
    common.add_argument("--free", action="store_true", help="only free listings")
    common.add_argument("--category", help='exact category, e.g. "Skill Set"')
    common.add_argument("--out", choices=["text", "image", "text_and_image"], dest="out_type")
    common.add_argument("--limit", type=int, default=25)

    ap = argparse.ArgumentParser(description="K-Prompt catalog helper", parents=[common])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", parents=[common], help="list listings")
    sp = sub.add_parser("search", parents=[common], help="substring search on title/description/keywords")
    sp.add_argument("terms", nargs="+")
    sub.add_parser("free", parents=[common], help="same as list --free")
    spp = sub.add_parser("show", parents=[common], help="one listing by id")
    spp.add_argument("id")
    cpp = sub.add_parser("content", parents=[common], help="original text of a free listing")
    cpp.add_argument("id")
    sub.add_parser("index", parents=[common], help="markdown snapshot of the whole catalog")
    a = ap.parse_args()

    if a.cmd == "index":
        data = get_json(a.api)
        ps = data.get("prompts", [])
        free = [p for p in ps if is_free(p)]
        print("# K-Prompt catalog index (snapshot)\n")
        print(f"Snapshot of `GET {a.api}` — {len(ps)} listings, {len(free)} free. "
              "The live API is always the source of truth.\n")
        print(f"Every listing opens at `{WEB}<id>`. "
              "`FREE` = original text readable and copyable at 0원; a KRW price = one-time "
              "purchase (소장); real-time execution is 10P single and 20P text+image.\n")

        def entry(p):
            desc = " ".join(str(p.get("description", "")).split())
            desc = desc if len(desc) <= 110 else desc[:109] + "…"
            print(f"- **{p.get('title')}** — {desc}  ")
            print(f"  `{p.get('id')}` · {p.get('category')} · {output_type(p)} · "
                  f"<{WEB}{p.get('id')}>")

        print("## Free listings\n")
        for p in sorted(free, key=lambda p: (cat_key(p.get('category')), p.get('title', ''))):
            entry(p)
        print("\n## Paid and execution-only listings\n")
        cats = sorted({p.get("category") or "Other" for p in ps if not is_free(p)}, key=cat_key)
        for c in cats:
            rows = [p for p in ps if (p.get("category") or "Other") == c and not is_free(p)]
            print(f"### {c} ({len(rows)})\n")
            for p in sorted(rows, key=lambda p: (p.get("price") or 0, p.get("title", ""))):
                print(f"- **{p.get('title')}** — {' '.join(str(p.get('description', '')).split())[:110]}  ")
                print(f"  `{p.get('id')}` · {price_label(p)} · {output_type(p)} · "
                      f"<{WEB}{p.get('id')}>")
            print()
        return

    if a.cmd == "content":
        status, body, msg = get_content(a.id)
        if status == 200:
            print(body)
        elif status == 403:
            print(f"locked (paid): {msg}", file=sys.stderr)
            sys.exit(3)
        elif status == 404:
            print(f"no API body (page only): {msg}", file=sys.stderr)
            sys.exit(4)
        else:
            print(f"content lookup failed: {msg}", file=sys.stderr)
            sys.exit(2)
        return

    if a.cmd == "show":
        d = get_json(f"{a.api}/{a.id}")
        p = strip(d.get("prompt", {}))
        p["id"] = a.id  # the API returns an empty id in detail responses
        p["url"] = WEB + a.id
        if a.json:
            print(json.dumps(p, ensure_ascii=False, indent=2))
            return
        print(f"{p.get('title')}\n{price_label(p)} · {p.get('category')} · {output_type(p)} · "
              f"{runnable(p)}\n{p['url']}\n\n{p.get('description', '')}")
        status, body, msg = get_content(a.id)
        if status == 200:
            print(f"\n--- original text (free, 0원 · {len(body)} chars) ---\n{body}")
        elif status == 403:
            print("\n(paid listing: the original is not public. Share the link and the price only.)")
        else:
            print("\n(no API body for this one; open the URL to read or copy it)")
        return

    data = get_json(a.api)
    rows = data.get("prompts", [])
    if a.cmd == "search":
        rows = [p for p in rows if matches(p, a.terms)]
    if a.cmd == "free":
        a.free = True
    rows = apply_filters(rows, a)
    rows.sort(key=lambda p: (not is_free(p), p.get("price") or 0, p.get("title", "")))
    if a.json:
        print(json.dumps([strip(p) for p in rows], ensure_ascii=False, indent=2))
        return
    for p in rows[:a.limit]:
        print(row(p))
    print(f"# {len(rows)} match(es); open any one with {WEB}<id>", file=sys.stderr)


if __name__ == "__main__":
    try:
        main()
    except urllib.error.URLError as e:  # network / DNS / TLS
        print(f"K-Prompt API unreachable: {e}", file=sys.stderr)
        sys.exit(2)
