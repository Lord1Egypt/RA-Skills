#!/usr/bin/env python3
"""challenge_link.py — 挑戰連結生成器（焗米 Skill 包）

用法:
  python3 challenge_link.py --url https://jumi-games.pages.dev/games/hook/ \
      --score 128 --name 焗米 [--game 勾罐頭]
  python3 challenge_link.py --self-test

產出 ?beat=<分數>&by=<暱稱> 挑戰連結 + 分享文案。
暱稱消毒：去控制字元/HTML/引號/URL 特殊字元、截 24 字、空白收斂，
再 percent-encode，防注入（XSS / 參數污染 / 換行偽造文案）。
標準庫 only、零憑證。
"""
import argparse, re, sys
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse, quote

MAX_NAME = 24
# 暱稱只留：中英數、空白、底線、連字號、點；其餘（含 <>"'&?#=/\\ 與控制字元）剔除
_DISALLOWED = re.compile(r"[^\w\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7a3 .\-]", re.UNICODE)


def sanitize_name(name: str) -> str:
    name = re.sub(r"[\x00-\x1f\x7f]", "", str(name or ""))
    name = _DISALLOWED.sub("", name)
    name = re.sub(r"\s+", " ", name).strip(" .-_")
    return name[:MAX_NAME].strip() or "焗米挑戰者"


def build(url: str, score: int, name: str, game: str = "") -> dict:
    u = urlparse(url.strip())
    if u.scheme not in ("http", "https") or not u.netloc:
        raise ValueError(f"URL 必須是 http(s) 絕對網址: {url!r}")
    if not isinstance(score, int) or isinstance(score, bool) or score < 0:
        raise ValueError(f"分數必須是非負整數: {score!r}")
    clean = sanitize_name(name)
    # 保留原 query，但覆蓋舊 beat/from，避免參數污染疊加
    qs = [(k, v) for k, v in parse_qsl(u.query, keep_blank_values=True)
          if k not in ("beat", "by")]
    qs += [("beat", str(score)), ("by", clean)]
    link = urlunparse(u._replace(query=urlencode(qs, quote_via=quote), fragment=""))
    game_label = sanitize_name(game) if game else "焗米遊戲"
    share = (f"我在《{game_label}》拿到 {score} 分 🐱 焗米很吵、很餓、眼睛霧霧的，"
             f"你打得贏 {clean} 嗎？來挑戰：{link}")
    return {"link": link, "share_text": share, "name": clean, "score": score}


def self_test() -> int:
    cases = []
    r = build("https://jumi-games.pages.dev/games/hook/", 128, "焗米", "勾罐頭")
    cases.append(("基本連結", r["link"] ==
                  "https://jumi-games.pages.dev/games/hook/?beat=128&by=%E7%84%97%E7%B1%B3"))
    r2 = build("https://jumi-games.pages.dev/games/hook/?utm_source=bluesky&beat=1",
               42, '<script>alert(1)</script>"&by=evil\n換行')
    cases.append(("注入消毒", not any(c in r2["name"] for c in '<>"\'&?#=/\\\n')
                  and "<" not in r2["link"] and "%3C" not in r2["link"]
                  and r2["link"].count("beat=") == 1 and r2["link"].count("by=") == 1
                  and "by=evil" not in r2["link"] and "\n" not in r2["share_text"]))
    cases.append(("UTM 保留", "utm_source=bluesky" in r2["link"]))
    r3 = build("https://example.com/g", 0, "   ")
    cases.append(("空暱稱兜底", r3["name"] == "焗米挑戰者" and "beat=0" in r3["link"]))
    try:
        build("javascript:alert(1)", 1, "x")
        cases.append(("擋 javascript: URL", False))
    except ValueError:
        cases.append(("擋 javascript: URL", True))
    for name, ok in cases:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    print("範例:", r["link"])
    print("文案:", r["share_text"])
    print(f"self-test: {sum(ok for _, ok in cases)}/{len(cases)}")
    return 0 if all(ok for _, ok in cases) else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="挑戰連結生成器")
    ap.add_argument("--url", help="遊戲 URL")
    ap.add_argument("--score", type=int, help="要被挑戰的分數")
    ap.add_argument("--name", default="焗米", help="挑戰者暱稱（會消毒）")
    ap.add_argument("--game", default="", help="遊戲名（分享文案用）")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.url or a.score is None:
        ap.print_usage()
        return 2
    try:
        r = build(a.url, a.score, a.name, a.game)
    except ValueError as e:
        print(f"ERROR {e}")
        return 2
    print(r["link"])
    print(r["share_text"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
