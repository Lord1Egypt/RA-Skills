"""Read selected configuration evidence from freshly rendered manufacturer pages."""

import argparse
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime
from html import unescape
from pathlib import Path

URL = "https://www.xiaomiev.com/skynomad/car-config"
YU7_URL = "https://www.xiaomiev.com/yu7"
SONG_PRO_URL = "https://www.byd.com/cn/parameter-comparison?goodsId=154"


def render(url=URL):
    candidates = []
    browser_names = ("chrome", "msedge") if url == SONG_PRO_URL else ("msedge", "chrome")
    locations = {
        "msedge": "Microsoft/Edge/Application/msedge.exe",
        "chrome": "Google/Chrome/Application/chrome.exe",
    }
    for name in browser_names:
        candidates.append(shutil.which(name))
        for key in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
            if directory := os.environ.get(key):
                candidates.append(str(Path(directory) / locations[name]))
    candidates.append(shutil.which("chromium"))
    browser = next((path for path in candidates if path and Path(path).is_file()), None)
    if not browser:
        raise RuntimeError("Installed Edge or Chromium browser unavailable")
    render_budget = 20000 if url == SONG_PRO_URL else 12000
    with tempfile.TemporaryDirectory(prefix="nev-n90-", ignore_cleanup_errors=True) as profile:
        return subprocess.run(
            [browser, "--headless", "--disable-gpu", "--no-first-run",
             f"--user-data-dir={profile}", f"--virtual-time-budget={render_budget}", "--dump-dom", url],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=45, check=True,
        ).stdout


def plain(html):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def extract(html):
    rows = []
    match_words = ("统一零售价", "N90 Max", "座椅布局", "座位数", "CLTC", "远山青",
                   "曜石黑", "武士黑", "电动门", "迎宾踏板")
    for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", html, re.S):
        cells = [plain(cell) for cell in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row, re.S)]
        if cells and any(word in cell for cell in cells for word in match_words):
            rows.append(" | ".join(cells))
    for note in re.findall(r"<div\b[^>]*>([^<>]*不支持单独选装[^<>]*)</div>", html):
        rows.append(plain(note))
    result = "\n".join(dict.fromkeys(rows))
    required = ("N90 Max 探索版", "武士黑套装", "曜石黑", "不支持单独选装")
    if not all(word in result for word in required):
        raise RuntimeError("Official configuration rows missing from the rendered page")
    return result


def extract_yu7(html):
    body = plain(re.sub(r"<(?:script|style)\b[^>]*>.*?</(?:script|style)>", "", html, flags=re.S))
    fields = (
        ("车型页起价", r"\d+(?:\.\d+)?\s*万\s*起"),
        ("GT 套装状态", r"(?:小米\s*)?YU7\s*GT\s*with Track Package\s*\d{4}\s*年\s*即将开放预售"),
        ("标准版快充", r"小米\s*YU7\s*标准版的快充需使用\s*≥\s*\d+\s*V\s*充电桩"),
    )
    rows = []
    for label, pattern in fields:
        match = re.search(pattern, body, re.I)
        rows.append(f"{label}：{match.group() if match else '本轮未读到对应字段'}")
    return "\n".join(rows)


def extract_song_pro(html):
    body = plain(re.sub(r"<(?:script|style)\b[^>]*>.*?</(?:script|style)>", "", html, flags=re.S))
    for note in re.finditer(r"(?:^|\s)\d+、\s*(.*?)(?=\s\d+、|$)", body):
        content = note[1]
        if all(field in content for field in ("220KM超越型", "301KM卓越型", "天神之眼", "选装价格")):
            return note[0].strip()
    raise RuntimeError("The official Song Pro option-price footnote was not found")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--yu7", action="store_true", help="read the YU7 model page")
    mode.add_argument("--song-pro", action="store_true", help="read the Song Pro option-price footnote")
    args = parser.parse_args()
    url, read = URL, extract
    if args.yu7:
        url, read = YU7_URL, extract_yu7
    if args.song_pro:
        url, read = SONG_PRO_URL, extract_song_pro
    try:
        result = read(render(url))
    except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Unable to verify current official page: {exc}") from exc
    print(f"{url}\n{datetime.now().astimezone().isoformat(timespec='seconds')}\n{result}")
