#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
quark_dl.py — 夸克网盘免登录直链下载器

核心能力：不登录、无 Cookie、无会员，直接从夸克网盘公开分享链接下载任意大小文件。

原理（三步）：
  1. POST /share/sharepage/token     用 pwd_id 换取游客 stoken（免登录）
  2. GET  /share/sharepage/detail    用 stoken 递归列出分享树（含每项的 share_fid_token）
  3. GET  /share/sharepage/rich_text/preview  用 fid + fid_token 换取 CDN 下载直链

关键点：夸克 PC 端 /file/download 接口只允许游客下载单张图片；
        但 H5 预览接口 rich_text/preview 对游客签发公开 CDN 直链，可下载任意大小文件。

用法：
  python quark_dl.py "https://pan.quark.cn/s/xxxxxx"                 # 列出文件树
  python quark_dl.py "https://pan.quark.cn/s/xxxxxx" -a              # 下载全部
  python quark_dl.py "https://pan.quark.cn/s/xxxxxx" -a -o ./out     # 指定输出目录
  python quark_dl.py "https://pan.quark.cn/s/xxxxxx" -f "关键词"     # 按关键词下载
  python quark_dl.py "https://pan.quark.cn/s/xxxxxx" -f "SK" -dry    # 试运行，只列匹配项

依赖：pip install requests
"""

import argparse
import json
import os
import shutil
import sys
import time
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote, urlparse
import crc64_utils
import url_guard

try:
    import requests
except ImportError:
    sys.exit("缺少依赖：请执行 pip install requests")

# ---------------------------------------------------------------- 常量配置

TOKEN_URL = "https://drive-pc.quark.cn/1/clouddrive/share/sharepage/token"
DETAIL_URL = "https://drive-pc.quark.cn/1/clouddrive/share/sharepage/detail"

# rich_text 预览（签发公开 CDN 直链，游客可用，主通道）
RICH_PREVIEW_URL = "https://drive.quark.cn/1/clouddrive/share/sharepage/rich_text/preview"

# video 预览回退通道（多组 base/fr/site 组合，逐个尝试）
VIDEO_ATTEMPTS = [
    ("https://drive.quark.cn/1/clouddrive", "h5", "https://vt.quark.cn"),
    ("https://drive.quark.cn/1/clouddrive", "pc", "https://pan.quark.cn"),
    ("https://drive-h.quark.cn/1/clouddrive", "h5", "https://pan.quark.cn"),
]

GUEST_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

CHUNK = 1024 * 1024          # 1 MiB 流式块
MAX_RETRY = 4                # 单文件最大重试次数
TIMEOUT = (20, 60)           # (连接, 读取) 超时

# Windows 非法文件名字符
_ILLEGAL = '<>:"/\\|?*'


# ---------------------------------------------------------------- 工具函数

def safe_name(name: str) -> str:
    """清理可用于文件系统的文件名。"""
    name = name.replace("\r", "").replace("\n", "")
    for ch in _ILLEGAL:
        name = name.replace(ch, "_")
    name = name.strip().strip(".")
    return name or "unnamed"


def human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f}{unit}" if unit != "B" else f"{n}{unit}"
        n /= 1024.0
    return f"{n:.1f}PB"


def parse_pwd_id(url_or_id: str) -> Tuple[str, str]:
    """
    从分享链接或纯 ID 中提取 (pwd_id, passcode)。
    支持：https://pan.quark.cn/s/b4f2c37ba597#/list/share
          https://pan.quark.cn/s/b4f2c37ba597?pwd=1234
          纯 ID
    """
    s = url_or_id.strip()
    # 提取码：?pwd=xxxx 或 URL 中的 pwd 参数
    passcode = ""
    if "pwd=" in s:
        passcode = s.split("pwd=", 1)[1].split("&", 1)[0].split("#", 1)[0]
    # 取 /s/ 之后的 ID
    if "/s/" in s:
        pwd_id = s.split("/s/", 1)[1]
    else:
        pwd_id = s
    pwd_id = pwd_id.split("?")[0].split("#")[0].strip("/")
    if not pwd_id:
        raise ValueError(f"无法从输入中解析出分享 ID：{url_or_id}")
    return pwd_id, passcode


# ---------------------------------------------------------------- 核心会话

class QuarkShare:
    def __init__(self, url_or_id: str, verbose: bool = True):
        self.pwd_id, self.passcode = parse_pwd_id(url_or_id)
        self.verbose = verbose
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": GUEST_UA,
            "Referer": "https://pan.quark.cn/",
            "Accept": "application/json, text/plain, */*",
        })
        self.stoken: Optional[str] = None
        self.author: str = ""
        self.title: str = ""

    def log(self, *args):
        if self.verbose:
            print(*args, flush=True)

    # ---- 步骤 1：换取游客 stoken ----
    def get_stoken(self) -> str:
        payload = {"pwd_id": self.pwd_id, "passcode": self.passcode}
        r = url_guard.guarded_post(self.session, TOKEN_URL, json=payload, timeout=TIMEOUT)
        d = r.json()
        if d.get("code") != 0 or not (d.get("data") or {}).get("stoken"):
            msg = d.get("message") or d.get("msg") or "unknown"
            raise RuntimeError(f"获取 stoken 失败（code={d.get('code')}）：{msg}")
        data = d["data"]
        self.stoken = data["stoken"]
        self.title = data.get("title", "") or ""
        author = data.get("author") or {}
        self.author = author.get("nick_name", "") or ""
        self.log(f"[i] 分享标题：{self.title or '(无)'}  分享者：{self.author or '(匿名)'}")
        return self.stoken

    def _ensure_stoken(self):
        if not self.stoken:
            self.get_stoken()

    # ---- 步骤 2：递归列举分享树 ----
    def list_dir(self, pdir_fid: str, fid_token: str) -> List[dict]:
        self._ensure_stoken()
        items: List[dict] = []
        page = 1
        while True:
            params = {
                "pr": "ucpro", "fr": "pc",
                "pwd_id": self.pwd_id, "stoken": self.stoken,
                "pdir_fid": pdir_fid, "force": 0,
                "_fetch_banner": 0, "_fetch_share": 0, "_fetch_total": 1,
                "_sort": "file_type:asc,file_name:asc",
                "share_fid_token": fid_token,
                "_page": page, "_size": 50,
            }
            r = url_guard.guarded_get(self.session, DETAIL_URL, params=params,
                                      timeout=TIMEOUT)
            d = r.json()
            if d.get("code") != 0:
                raise RuntimeError(f"列目录失败（code={d.get('code')}）：{d.get('message')}")
            data = d.get("data") or {}
            batch = data.get("list") or []
            meta = d.get("metadata") or {}
            size = meta.get("_size", 50)
            count = meta.get("_count", len(batch))
            total = meta.get("_total", len(batch))
            items.extend(batch)
            if count < size or page * size >= total:
                break
            page += 1
        return items

    def walk(self, root_fid: str = "0", root_token: str = "", base: str = "") -> List[dict]:
        """
        递归遍历，返回扁平文件列表。
        每项：{path, name, fid, tok, size, is_dir}
        """
        out: List[dict] = []
        seen = set()

        def rec(fid, tok, prefix):
            key = (fid, prefix)
            if key in seen:
                return
            seen.add(key)
            for f in self.list_dir(fid, tok):
                name = f.get("file_name", "")
                is_dir = f.get("file_type") == 0
                cfid = f.get("fid", "")
                ctok = f.get("share_fid_token", "") or ""
                fsize = f.get("size", 0) or 0
                path = f"{prefix}/{name}" if prefix else name
                if is_dir:
                    out.append({"path": path, "name": name, "fid": cfid,
                                "tok": ctok, "size": 0, "is_dir": True})
                    rec(cfid, ctok, path)
                else:
                    out.append({"path": path, "name": name, "fid": cfid,
                                "tok": ctok, "size": fsize, "is_dir": False})

        rec(root_fid, root_token, base)
        return out

    def tree(self) -> List[dict]:
        """从根目录开始遍历整个分享。"""
        # 根目录 fid 固定为 0，root_token 为空即可
        return self.walk("0", "")

    # ---- 步骤 3：换取 CDN 下载直链 ----
    def _rich_preview(self, fid: str, fid_token: str) -> Optional[str]:
        headers = {
            "User-Agent": GUEST_UA,
            "Accept": "application/json, text/plain, */*",
            "Referer": "https://vt.quark.cn/",
            "Origin": "https://vt.quark.cn",
            "x-clouddrive-st": "null",
        }
        params = {
            "fid": fid, "fid_token": fid_token,
            "fr": "h5", "pr": "ucpro",
            "pwd_id": self.pwd_id, "stoken": self.stoken,
        }
        try:
            r = url_guard.guarded_get(self.session, RICH_PREVIEW_URL,
                                      params=params, headers=headers,
                                      timeout=TIMEOUT)
            if "text/html" in r.headers.get("Content-Type", "").lower():
                return None
            d = r.json()
            if d.get("code") != 0:
                return None
            return (d.get("data") or {}).get("download_url") or None
        except url_guard.BlockedURL:
            raise
        except Exception:
            return None

    def _video_preview(self, fid: str, fid_token: str) -> Optional[str]:
        for base, fr, site in VIDEO_ATTEMPTS:
            headers = {
                "User-Agent": GUEST_UA,
                "Accept": "application/json, text/plain, */*",
                "Referer": site + "/",
                "Origin": site,
                "x-clouddrive-st": "null",
            }
            params = {
                "fid": fid, "fid_token": fid_token,
                "fr": fr, "pr": "ucpro",
                "pwd_id": self.pwd_id, "stoken": self.stoken,
                "resolution": "low,normal,high,super,2k,4k",
                "supports": "fmp4,m3u8,dolby_vision",
            }
            try:
                r = url_guard.guarded_get(self.session,
                                          base + "/share/sharepage/video/preview",
                                          params=params, headers=headers,
                                          timeout=TIMEOUT)
                if "text/html" in r.headers.get("Content-Type", "").lower():
                    continue
                d = r.json()
                if d.get("code") != 0:
                    continue
                data = d.get("data") or {}
                # 从预览数据里找出第一个公开 CDN 的文件地址
                for v in _iter_video_urls(data):
                    if "drive.quark.cn" in v or "dl-c-" in v:
                        return v
            except url_guard.BlockedURL:
                raise
            except Exception:
                continue
        return None

    def get_direct_url(self, fid: str, fid_token: str) -> Optional[str]:
        self._ensure_stoken()
        url = self._rich_preview(fid, fid_token)
        if url:
            url_guard.check_url(url)
            return url
        video = self._video_preview(fid, fid_token)
        if video:
            url_guard.check_url(video)
            return video
        return None

    def probe_digest(self, fid: str, fid_token: str) -> Optional[Tuple[str, object]]:
        """只取响应头里的服务端权威摘要（Range: bytes=0-0，不下行整文件）。"""
        url = self.get_direct_url(fid, fid_token)
        if not url:
            return None
        dl = requests.Session()
        dl.headers.update({"User-Agent": GUEST_UA, "Accept": "*/*"})
        try:
            with url_guard.guarded_get(dl, url, headers={"Range": "bytes=0-0"},
                                       stream=True, timeout=(15, 30)) as r:
                return crc64_utils.digest_from_headers(r.headers)
        except Exception:
            return None

    # ---- 下载 ----
    def download(self, url: str, dest: str, expect_size: int = 0,
                 resume: bool = True) -> bool:
        """流式下载到 dest，支持断点续传、大小校验、失败重试。

        使用独立的干净会话下载 CDN 直链，避免 API 会话的 Cookie / Origin /
        x-clouddrive-st 等请求头污染导致 CDN 返回 403 / SSL 异常。
        """
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        part = dest + ".part"
        dl = requests.Session()
        dl.headers.update({"User-Agent": GUEST_UA, "Accept": "*/*"})
        for attempt in range(1, MAX_RETRY + 1):
            start = 0
            mode = "wb"
            if resume and os.path.exists(part):
                have = os.path.getsize(part)
                if have > 0:
                    start = have
                    mode = "ab"
            headers = {"Range": f"bytes={start}-"} if start > 0 else {}
            try:
                with url_guard.guarded_get(dl, url, headers=headers,
                                           stream=True, timeout=TIMEOUT) as r:
                    if r.status_code == 416:          # 服务端不支持续传 / 区间已完成
                        with url_guard.guarded_get(dl, url, stream=True,
                                                   timeout=TIMEOUT) as r2:
                            r2.raise_for_status()
                            dig = crc64_utils.digest_from_headers(r2.headers)
                            return self._write_stream(r2, part, dest, 0, "wb",
                                                      expect_size, dig)
                    r.raise_for_status()
                    dig = crc64_utils.digest_from_headers(r.headers)
                    return self._write_stream(r, part, dest, start, mode,
                                              expect_size, dig)
            except Exception as e:
                self.log(f"    [!] 第 {attempt}/{MAX_RETRY} 次失败：{str(e)[:100]}")
                time.sleep(1.0 * attempt)
        return False

    def _write_stream(self, resp, part, dest, start, mode, expect_size,
                      digist=None) -> bool:
        with open(part, mode) as f:
            for chunk in resp.iter_content(CHUNK):
                if chunk:
                    f.write(chunk)
        got = os.path.getsize(part)
        if expect_size and got != expect_size:
            self.log(f"    [!] 大小不符 {got}/{expect_size}，清理重下")
            try:
                os.remove(part)
            except OSError:
                pass
            return False
        ok, info = crc64_utils.verify_digest(part, digist)
        if ok is False:
            self.log(f"    [!] 校验失败：{info}，删除 {os.path.basename(part)} 重试")
            try:
                os.remove(part)
            except OSError:
                pass
            return False
        if ok is None:
            self.log(f"    [?] 未验证：{info}")
        elif info:
            self.log(f"    [校验通过] {info}")
        os.replace(part, dest)
        return True


def _iter_video_urls(data: dict):
    """递归遍历视频预览 JSON，产出所有可能的 URL 字符串。"""
    if isinstance(data, dict):
        for v in data.values():
            yield from _iter_video_urls(v)
    elif isinstance(data, list):
        for v in data:
            yield from _iter_video_urls(v)
    elif isinstance(data, str):
        if data.startswith("http"):
            yield data


# ---------------------------------------------------------------- 流程编排

def cmd_list(qs: QuarkShare):
    qs.get_stoken()
    files = qs.tree()
    print(f"\n文件树（{len(files)} 项）：")
    total = 0
    for e in files:
        mark = "📁" if e["is_dir"] else "📄"
        size = human_size(e["size"]) if not e["is_dir"] else ""
        total += e["size"]
        print(f"  {mark} {size:>10}  {e['path']}")
        if not e["is_dir"]:
            print(f"       fid={e['fid']}  tok={e['tok']}")
    print(f"\n合计 {human_size(total)}")


def cmd_download(qs: QuarkShare, args):
    qs.get_stoken()
    files = qs.walk(args.root_fid, args.root_token, args.base.rstrip("/")) if args.base else qs.tree()
    files = [e for e in files if not e["is_dir"]]

    if args.filter:
        kws = [k.strip() for k in args.filter.split(",") if k.strip()]
        files = [e for e in files if any(k.lower() in e["path"].lower() for k in kws)]
    if args.fid:
        files = [e for e in files if e["fid"] in args.fid]

    print(f"\n选中 {len(files)} 个文件，共 {human_size(sum(e['size'] for e in files))}")
    for e in files:
        print(f"  - {e['path']}  ({human_size(e['size'])})")

    if args.dry:
        print("\n[dry-run] 未实际下载。")
        return

    # 已存在文件不再只凭大小判成功：跳过前按服务端权威摘要复核
    out_root = os.path.abspath(args.output)
    ok = fail = skip = unverified = 0
    for i, e in enumerate(files, 1):
        rel = e["path"]
        dest = os.path.join(out_root, *[safe_name(p) for p in rel.split("/")])
        print(f"\n[{i}/{len(files)}] {rel}")
        if os.path.exists(dest) and os.path.getsize(dest) == e["size"]:
            dig = qs.probe_digest(e["fid"], e["tok"])
            vok, vinfo = crc64_utils.verify_digest(dest, dig)
            if vok is True:
                print(f"    [skip] 已存在，摘要校验通过：{vinfo}")
                skip += 1
                continue
            if vok is None:
                print("    [skip] 已存在，未验证（未取得服务端权威摘要或无法计算）")
                skip += 1
                unverified += 1
                continue
            print(f"    [!] 已存在但摘要不一致（{vinfo}），重新下载")
        url = qs.get_direct_url(e["fid"], e["tok"])
        if not url:
            print("    [FAIL] 无法获取下载直链")
            fail += 1
            continue
        if qs.download(url, dest, e["size"], resume=not args.no_resume):
            print(f"    [OK] {human_size(e['size'])} -> {dest}")
            ok += 1
        else:
            print("    [FAIL] 下载未完成")
            fail += 1

    print(f"\n结果：成功 {ok}，失败 {fail}，跳过 {skip}（其中未验证 {unverified}），输出目录 {out_root}")


# ---------------------------------------------------------------- CLI

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="夸克网盘免登录直链下载器（无需 Cookie / 会员）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例：\n"
               "  python quark_dl.py 'https://pan.quark.cn/s/xxxxxx' -a\n"
               "  python quark_dl.py 'https://pan.quark.cn/s/xxxxxx' -f 'SK' -o ./out\n")
    p.add_argument("url", help="分享链接或纯分享 ID")
    p.add_argument("-a", "--all", action="store_true", help="下载全部文件")
    p.add_argument("-l", "--list", action="store_true", help="仅列出文件树")
    p.add_argument("-f", "--filter", help="按文件名关键词下载，多个用逗号分隔")
    p.add_argument("--fid", action="append", default=[], help="按文件 fid 下载，可重复")
    p.add_argument("-o", "--output", default="./downloads", help="输出目录（默认 ./downloads）")
    p.add_argument("--root-fid", default="0", help="起始目录 fid（默认 0 根目录）")
    p.add_argument("--root-token", default="", help="起始目录 share_fid_token")
    p.add_argument("--base", default="", help="输出路径前缀（相对输出目录）")
    p.add_argument("-dry", "--dry", action="store_true", help="试运行，不实际下载")
    p.add_argument("--no-resume", action="store_true", help="禁用断点续传")
    p.add_argument("-q", "--quiet", action="store_true", help="静默模式")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    qs = QuarkShare(args.url, verbose=not args.quiet)
    try:
        if args.list or not (args.all or args.filter or args.fid):
            cmd_list(qs)
        else:
            cmd_download(qs, args)
    except Exception as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
