#!/usr/bin/env python3
"""抓取线上页面源码到本地，供 `baidu-seo-cli check --file` 使用。

check 只吃本地文件，而多数人的页面在线上，这个脚本负责把「线上 URL」变成「本地 HTML」。

用法：
    python scripts/fetch_page.py https://your.site/app.html
    python scripts/fetch_page.py https://your.site/app.html -o app/index.html
    python scripts/fetch_page.py https://a.site/x.html https://b.site/y.html --dir pages/

退出码：0 成功；1 有页面失败；2 参数错误。
"""

from __future__ import annotations

import argparse
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def guess_name(url: str) -> str:
    path = urllib.parse.urlparse(url).path
    name = os.path.basename(path) or "index"
    if not name.lower().endswith((".html", ".htm")):
        name += ".html"
    # 去掉查询串可能带来的非法字符
    name = re.sub(r'[\\/:*?"<>|]+', "_", name)
    return name


def build_ssl_context(insecure: bool) -> ssl.SSLContext | None:
    """Windows 上的系统 Python 常缺 CA 证书，优先用 certifi，其次退回系统默认。"""
    if insecure:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx
    try:
        import certifi  # type: ignore[import-not-found]

        return ssl.create_default_context(cafile=certifi.where())
    except Exception:  # noqa: BLE001 - 没装 certifi 就用系统默认
        return None


def fetch(url: str, timeout: float, ctx: ssl.SSLContext | None = None) -> tuple[bool, str, bytes]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            raw = resp.read()
            charset = resp.headers.get_content_charset()
            final_url = resp.geturl()
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code} {e.reason}", b""
    except Exception as e:  # noqa: BLE001 - 网络错误统一给出可读信息
        return False, f"{type(e).__name__}: {e}", b""

    # 优先用响应头 charset，其次 <meta charset>，都没有按 utf-8 处理
    if not charset:
        m = re.search(rb'<meta[^>]+charset=["\']?([\w-]+)', raw[:2048], re.I)
        if m:
            charset = m.group(1).decode("ascii", "ignore")
    text = raw.decode(charset or "utf-8", errors="replace")
    if final_url != url:
        print(f"  ↪ 重定向到 {final_url}", file=sys.stderr)
    return True, text, raw


def main() -> int:
    ap = argparse.ArgumentParser(description="抓取线上页面源码到本地（配合 baidu-seo-cli check 使用）")
    ap.add_argument("urls", nargs="+", help="一个或多个线上页面 URL")
    ap.add_argument("-o", "--output", help="单页面时的输出文件路径")
    ap.add_argument("--dir", default="pages", help="多页面时的输出目录（默认 pages/）")
    ap.add_argument("--timeout", type=float, default=30.0, help="单页超时秒数（默认 30）")
    ap.add_argument(
        "--insecure",
        action="store_true",
        help="跳过 TLS 证书校验（仅在报 CERTIFICATE_VERIFY_FAILED 且确认站点可信时使用）",
    )
    args = ap.parse_args()

    if args.output and len(args.urls) > 1:
        ap.error("-o/--output 只能用于单页面，多页面请用 --dir")

    ctx = build_ssl_context(args.insecure)
    if args.insecure:
        print("! 已关闭 TLS 证书校验（--insecure）", file=sys.stderr)

    failed = 0
    for url in args.urls:
        if not url.startswith(("http://", "https://")):
            print(f"✗ 不是合法 http(s) URL：{url}", file=sys.stderr)
            failed += 1
            continue

        ok, payload, raw = fetch(url, args.timeout, ctx)
        if not ok:
            print(f"✗ {url}\n  {payload}", file=sys.stderr)
            failed += 1
            continue

        out = args.output or os.path.join(args.dir, guess_name(url))
        parent = os.path.dirname(os.path.abspath(out))
        os.makedirs(parent, exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="") as f:
            f.write(payload)
        print(f"✓ {url}\n  → {out}（{len(raw)} 字节）")

    if failed:
        print(f"\n{len(args.urls) - failed} 个成功，{failed} 个失败", file=sys.stderr)
        print("失败常见原因：URL 打错、页面需要登录、服务器拒绝非浏览器 UA、网络不通。", file=sys.stderr)
        return 1
    print("\n下一步：<CLI> check --file <上面的文件> --json", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
