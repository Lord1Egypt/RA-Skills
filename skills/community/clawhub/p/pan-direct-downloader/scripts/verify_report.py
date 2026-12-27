#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""下载后验收对账单：记录字节数、服务端权威摘要、本地实测值与判定，落盘可存档。"""

import datetime
import os
import time


def fmt_digest(digest):
    """把 (kind, value) 格式化成可读字符串；无摘要返回空串。"""
    if not digest or len(digest) != 2:
        return ""
    kind, value = digest
    return f"{str(kind).upper()} {value}"


class ReportRecorder:
    def __init__(self, url="", out_dir="", lang="zh"):
        self.url = url
        self.out_dir = out_dir
        self.lang = "en" if lang == "en" else "zh"
        self.started = time.monotonic()
        self.items = []

    def add(self, path, size, expect_size=0, ok=True, skipped=False,
            digest=None, verify_ok=None, verify_info="", elapsed=0.0, note=""):
        self.items.append({
            "path": path, "size": size, "expect_size": expect_size,
            "ok": bool(ok), "skipped": bool(skipped),
            "digest": fmt_digest(digest),
            "verify_ok": verify_ok, "verify_info": verify_info or "",
            "elapsed": elapsed, "note": note or "",
        })

    def summary(self):
        ok = sum(1 for x in self.items if x["ok"] and not x["skipped"])
        skip = sum(1 for x in self.items if x["skipped"])
        fail = sum(1 for x in self.items if not x["ok"])
        return ok, fail, skip

    def text(self):
        zh = self.lang == "zh"
        ok, fail, skip = self.summary()
        total = sum(x["size"] for x in self.items if x["ok"])
        total_time = time.monotonic() - self.started
        L = []
        L.append("网盘直链下载器 · 验收对账单" if zh else "Pan Direct Downloader - Verification Report")
        L.append("=" * 74)
        L.append(f"{'时间 / Time':<16}: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        L.append(f"{'分享链接 / Share':<16}: {self.url}")
        L.append(f"{'保存目录 / Output':<16}: {self.out_dir}")
        L.append(f"{'汇总 / Summary':<16}: " + (
            f"成功 {ok} · 失败 {fail} · 跳过 {skip} · 合计 {total:,} 字节 · 用时 {total_time:.1f}s"
            if zh else
            f"{ok} succeeded, {fail} failed, {skip} skipped, {total:,} bytes, {total_time:.1f}s"))
        L.append("=" * 74)
        for idx, x in enumerate(self.items, 1):
            status = "跳过 SKIP" if x["skipped"] else ("通过 OK" if x["ok"] else "失败 FAIL")
            L.append(f"[{idx:02d}] [{status}] {x['path']}")
            size_line = (f"     大小: {x['size']:,} bytes" + (f" / 预期 {x['expect_size']:,}" if x["expect_size"] else "")
                         if zh else
                         f"     Size: {x['size']:,} bytes" + (f" / expected {x['expect_size']:,}" if x["expect_size"] else ""))
            L.append(size_line)
            if x["digest"]:
                L.append(f"     {'服务端权威摘要':<12}: {x['digest']}" if zh else f"     {'Server digest':<12}: {x['digest']}")
                if x["verify_info"] and x["verify_ok"] is True:
                    L.append(f"     {'本地实测一致':<12}: {x['verify_info']}" if zh else f"     {'Local verified':<12}: {x['verify_info']}")
                elif x["verify_ok"] is None:
                    L.append(f"     {'本地未验证':<12}: {x['verify_info'] or 'unverified'}" if zh else f"     {'Unverified':<12}: {x['verify_info'] or 'unverified'}")
            elif not x["skipped"] and x["ok"]:
                L.append("     服务端未提供权威摘要，仅完成大小校验" if zh
                         else "     No server digest available; size check only")
            if x["note"]:
                L.append(f"     {'备注':<12}: {x['note']}" if zh else f"     {'Note':<12}: {x['note']}")
            if x["elapsed"]:
                L.append(f"     {'耗时':<12}: {x['elapsed']:.1f}s" if zh else f"     {'Elapsed':<12}: {x['elapsed']:.1f}s")
        L.append("")
        L.append(("说明：CRC64/MD5 为服务端整文件权威摘要，与本地实测逐字节比对；"
                  "跳过项沿用已存在文件，未重新校验。" if zh else
                  "Note: CRC64/MD5 are authoritative whole-file server digests compared with local computation; "
                  "skipped items reuse existing files without re-verification."))
        return "\n".join(L) + "\n"

    def save(self):
        """把对账单写入保存目录，返回文件路径；失败返回空串。"""
        try:
            os.makedirs(self.out_dir, exist_ok=True)
            stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            path = os.path.join(self.out_dir, f"verification_report_{stamp}.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.text())
            return path
        except Exception:
            return ""
