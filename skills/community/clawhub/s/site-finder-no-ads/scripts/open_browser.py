#!/usr/bin/env python3
"""在系统默认浏览器中打开已核验的官方网站 URL（跨平台，无第三方依赖）。"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from urllib.parse import urlparse

MAX_URL_LEN = 2048


def validate_url(raw: str) -> tuple[str | None, str | None]:
    url = (raw or "").strip()
    if not url:
        return None, "空 URL"
    if len(url) > MAX_URL_LEN:
        return None, "URL 过长"
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in url):
        return None, "URL 含控制字符"
    parsed = urlparse(url)
    if parsed.scheme.lower() not in ("http", "https"):
        return None, "仅允许 http/https 链接"
    if not parsed.netloc or any(ch in parsed.netloc for ch in "\\<>\"'`"):
        return None, "无效主机名"
    return url, None


def _spawn(cmd: list[str]) -> bool:
    try:
        subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        return True
    except OSError:
        return False


def open_one(url: str, dry_run: bool = False) -> dict:
    clean, err = validate_url(url)
    if err:
        return {"url": url, "ok": False, "message": err, "method": "validation"}

    if sys.platform == "win32":
        method = "os.startfile (Windows 默认浏览器)"
        if dry_run:
            return {"url": clean, "ok": True, "message": "将打开", "method": method}
        startfile = getattr(os, "startfile", None)
        if startfile is not None:
            try:
                startfile(clean)
                return {"url": clean, "ok": True, "message": "已用默认浏览器打开", "method": method}
            except OSError:
                pass
        if _spawn(["cmd", "/c", "start", "", clean]):
            return {"url": clean, "ok": True, "message": "已用默认浏览器打开", "method": "cmd start"}
        return {"url": clean, "ok": False, "message": "无法调用默认浏览器", "method": method}

    if sys.platform == "darwin":
        method = "open (macOS 默认浏览器)"
        if dry_run:
            return {"url": clean, "ok": True, "message": "将打开", "method": method}
        if _spawn(["open", clean]):
            return {"url": clean, "ok": True, "message": "已用默认浏览器打开", "method": method}
        return {"url": clean, "ok": False, "message": "open 命令调用失败", "method": method}

    method = "xdg-open (Linux 默认浏览器)"
    if dry_run:
        return {"url": clean, "ok": True, "message": "将打开", "method": method}
    for candidate in ("xdg-open", "gnome-open", "kde-open5"):
        exe = shutil.which(candidate)
        if exe and _spawn([exe, clean]):
            return {"url": clean, "ok": True, "message": "已用默认浏览器打开", "method": candidate}
    return {"url": clean, "ok": False, "message": "未找到可用的默认浏览器启动器", "method": method}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="在系统默认浏览器中打开已核验的官网链接")
    parser.add_argument("urls", nargs="+", help="一个或多个 http/https 官网链接")
    parser.add_argument("--dry-run", action="store_true", help="只校验并打印调用计划，不真正打开")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    args = parser.parse_args(argv)

    results = [open_one(url, dry_run=args.dry_run) for url in args.urls]
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for item in results:
            status = "OK" if item["ok"] else "FAIL"
            print(f"[{status}] {item['message']}：{item['url']}（{item['method']}）")
    return 0 if all(item["ok"] for item in results) else 1


if __name__ == "__main__":
    sys.exit(main())
