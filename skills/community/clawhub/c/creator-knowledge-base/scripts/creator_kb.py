#!/usr/bin/env python3
"""creator_kb: one creator's videos -> a folder of Markdown files for an AI knowledge base (LinkDigest API).

    export LINKDIGEST_API_KEY=ld_live_...
    python3 creator_kb.py "<主页链接>"                      # 先读 3 条看看
    python3 creator_kb.py "<主页链接>" --price               # 只看 TA 有多少条、读完大约多少积分，不读
    python3 creator_kb.py "<主页链接>" --count 200           # 读 200 条；中断了再跑一次，接着读
    python3 creator_kb.py "<主页链接>" --sort new --count 20 # 只追新作品
    python3 creator_kb.py "<主页链接>" --count 200 --one-file # 另外每批合成一个文件（NotebookLM 免费版最多 50 个来源）

Douyin, Bilibili, Xiaohongshu. The link is a home page, or on Douyin and Bilibili any video of theirs; a whole share text works.
Nothing is downloaded or transcribed on this computer: no video files, no Whisper, no graphics card, no cookie of the platform.
Standard library only, Python 3.9+. Talks only to linkdigest.dev.

Exit codes: 0 ok, 2 bad arguments or no key, 3 key refused, 4 not enough credits, 5 no creator behind the link, 7 timed out.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile

SITE = os.environ.get("LINKDIGEST_BASE_URL", "https://linkdigest.dev").rstrip("/")
BATCH = SITE + "/api/v1/digest/batch"
KEYS = "https://linkdigest.dev/signin?ref=skill-creator-knowledge-base&next=/app/keys"
UA = "creator-knowledge-base-skill/1.0 (+https://github.com/jcaiagent7143-ui/linkdigest-mcp)"
A_CALL = 50  # posts asked for in one request; a free account is given 10
PLACE = ".linkdigest.json"  # where the last run stopped, inside the output folder


class Stop(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def log(message: str) -> None:
    print(message, file=sys.stderr)


def ask(key: str, method: str, url: str, body: dict | None, until: float) -> tuple[int, bytes]:
    """One request. A list that is still being fetched (503) is asked for again; a refusal ends the run with its own words."""
    while True:
        request = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None,
                                         headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": UA})
        try:
            with urllib.request.urlopen(request, timeout=90) as answer:
                return answer.status, answer.read()
        except urllib.error.HTTPError as error:
            raw, wait = error.read(), error.headers.get("Retry-After") or "10"
            if error.code in (429, 503) and wait.isdigit() and time.time() + int(wait) < until and int(wait) <= 120:
                time.sleep(int(wait))
                continue
            raise Stop({401: 3, 402: 4, 422: 5, 503: 7, 504: 7}.get(error.code, 2), said(raw) or f"HTTP {error.code}") from None
        except (urllib.error.URLError, TimeoutError) as error:
            if time.time() + 10 > until:
                raise Stop(7, f"连不上 linkdigest.dev：{error}") from None
            time.sleep(5)


def said(raw: bytes) -> str:
    """What the service says of a refusal, with the pay link when credits are missing."""
    try:
        told = json.loads(raw)
    except ValueError:
        return ""
    lines = [told.get("error_zh") or told.get("error") or "", told.get("next_zh") or told.get("next") or ""]
    return "\n".join(line for line in dict.fromkeys(lines) if line)


def unpack(raw: bytes, folder: pathlib.Path, names: dict[str, str]) -> list[pathlib.Path]:
    """The posts of one batch as files, numbered on over the batches; the batch's own list goes to 目录/. `names` knows the file of
    every post by its link, so a post read again is written over, not added. A name in the archive can never lead out of the folder."""
    written = []
    first = len(names) + 1
    with zipfile.ZipFile(io.BytesIO(raw)) as box:
        for name in sorted(n for n in box.namelist() if n.endswith(".md")):
            title = re.sub(r"[\\/:*?\"<>|\x00-\x1f]+", " ", pathlib.PurePosixPath(name).name)
            number, _, title = title.partition(" ") if re.match(r"\d+ ", title) else ("", "", title)
            text = box.read(name).decode("utf-8")
            if number and not int(number):
                (folder / "目录").mkdir(exist_ok=True)
                (folder / "目录" / f"第 {first} 条起.md").write_text(text, encoding="utf-8")
                continue
            link = re.search(r"<(https?://[^>\s]+)>", text)
            post = link[1] if link else title
            names.setdefault(post, f"{len(names) + 1:03d} {title.strip(' .') or '未命名.md'}")
            path = folder / names[post]
            path.write_text(text, encoding="utf-8")
            written.append(path)
    return written


def price(key: str, link: str, sort: str, until: float) -> None:
    _, raw = ask(key, "POST", BATCH, {"creator": link, "count": A_CALL, "sort": sort, "dry_run": True, "pay": True}, until)
    told = json.loads(raw)
    whole = told.get("all_posts_estimate") or {}
    log(f"{told['creator'].get('name') or 'TA'}：{told['creator'].get('posts') or '?'} 条作品。")
    log(f"前 {told.get('taken', 0)} 条约 {told.get('credits_estimate', '?')} 积分" + (f"；全部约 {whole['credits']} 积分" if whole.get("credits") else "") + "。读过的 0 积分。")
    if told.get("credits_listing"):
        log(f"列出这一页用了 {told['credits_listing']} 积分。")


def run(args: argparse.Namespace, key: str) -> int:
    until = time.time() + args.timeout
    if args.price:
        price(key, args.link, args.sort, until)
        return 0
    out = pathlib.Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    place = out / PLACE
    kept = json.loads(place.read_text(encoding="utf-8")) if place.is_file() else {}
    names = kept.setdefault("files", {})
    here = f"{args.sort}|{args.link}"
    # The newest first starts at the top again, to meet what is new; the most liked goes on where it stopped.
    cursor = kept.get(here) if args.sort == "hot" and not args.again else None
    if cursor == "end":
        log("TA 的作品上次已经读到最后了。要追新作品：--sort new；要重新来：--again")
        return 0
    if cursor:
        log("从上次停下的地方接着读。")
    done = spent = batches = 0
    while done < args.count:
        _, raw = ask(key, "POST", BATCH, {"creator": args.link, "count": min(A_CALL, args.count - done), "sort": args.sort, "cursor": cursor}, until)
        batch = json.loads(raw)
        taken = batch.get("taken") or 0
        log(f"{batch['creator'].get('name') or 'TA'}：这一批 {taken} 条，约 {batch.get('credits_estimate', '?')} 积分，正在读…")
        if batch.get("batch_id"):
            url = f"{BATCH}/{batch['batch_id']}?format=zip&lang=zh&wait=20"
            status, raw = ask(key, "GET", url, None, until)
            while status == 202:
                if time.time() > until:
                    raise Stop(7, "还没读完。过一会儿再跑同一条命令：读好的不会再收积分。")
                time.sleep(1)
                status, raw = ask(key, "GET", url, None, until)
            files = unpack(raw, out, names)
            batches += 1
            log(f"写好 {len(files)} 个文件。")
            if args.one_file and files:
                merged = out / "合并" / f"{(batch['creator'].get('name') or '博主').replace('/', ' ')} {time.strftime('%Y%m%d-%H%M')} 第{batches}批.md"
                merged.parent.mkdir(exist_ok=True)
                merged.write_text("\n\n---\n\n".join(f.read_text(encoding="utf-8").strip() for f in files) + "\n", encoding="utf-8")
        done += taken
        spent += batch.get("credits_estimate") or 0
        cursor = batch.get("cursor")
        kept[here] = cursor or "end"
        place.write_text(json.dumps(kept, ensure_ascii=False, indent=1), encoding="utf-8")
        if batch.get("stopped"):
            log(batch.get("next_zh") or batch.get("next") or "积分用完了。")
            break
        if not cursor or not taken:
            break
    log(f"一共 {done} 条，约 {spent} 积分。文件在：")
    print(out)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="一位博主的视频批量转成文字，每条一个 Markdown 文件，放进 NotebookLM / Dify / Obsidian 当知识库")
    p.add_argument("link", nargs="?", default="", help="抖音、B站、小红书的博主主页链接；抖音和 B站也可以是 TA 的任意一条视频，整段分享文案也行")
    p.add_argument("--count", type=int, default=3, help="读几条（默认 3，先看看效果再调大）")
    p.add_argument("--sort", choices=("hot", "new"), default="hot", help="hot=点赞（B站播放）最多的先读；new=最新的先读。小红书只有 new")
    p.add_argument("--out", default="知识库", help="输出文件夹（默认 ./知识库）")
    p.add_argument("--one-file", action="store_true", help="每批另外合成一个文件，放在 合并/ 里")
    p.add_argument("--price", action="store_true", help="只看有多少条、大约多少积分，不读（没人列过的一页收 1 积分，小红书 4）")
    p.add_argument("--again", action="store_true", help="从头开始，不接着上次")
    p.add_argument("--timeout", type=int, default=3600, help="最多等多少秒（默认 3600）")
    args = p.parse_args(argv)
    key = os.environ.get("LINKDIGEST_API_KEY", "").strip()
    try:
        if not args.link.strip():
            raise Stop(2, "给一个博主的主页链接，例如：python3 creator_kb.py \"https://www.douyin.com/user/…\"")
        if args.count < 1:
            raise Stop(2, "--count 要大于 0")
        if not key:
            raise Stop(2, f"需要 LINKDIGEST_API_KEY：在 {KEYS} 创建（注册送 5 积分，不用绑卡），然后 export LINKDIGEST_API_KEY=ld_live_...")
        return run(args, key)
    except Stop as stop:
        log(str(stop))
        return stop.code


if __name__ == "__main__":
    sys.exit(main())
