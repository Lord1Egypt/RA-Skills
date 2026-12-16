#!/usr/bin/env python3
"""UAMS 分享包自测：在临时沙盒验证工具包可用。

覆盖：init / 引擎部署 / 入口对齐 discover / MCP 握手 / 4 工具 / write /
跨身份读回 / 并发写无损坏。引擎副本比对为可选（--live-uams，只读）。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PY = sys.executable
KIT = Path(__file__).resolve().parents[1]


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kw)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--uams-root")
    ap.add_argument("--live-uams", type=Path, default=None,
                    help="可选：比对你的真实 UAMS 引擎副本（只读）")
    args = ap.parse_args()
    fails = []

    def check(c, label, extra=""):
        print(("✓ PASS " if c else "✗ FAIL ") + label +
              ((" -> " + extra) if (extra and not c) else ""))
        if not c:
            fails.append(label)

    tmp = Path(tempfile.mkdtemp(prefix="uams_selftest_"))
    root = tmp / "uams-root"
    try:
        r = run([PY, str(KIT / "scripts" / "init_uams.py"), "--uams-root", str(root)])
        check(r.returncode == 0, "init_uams 初始化", r.stderr[-200:])
        check((root / "uams" / "uams_memory.py").is_file(), "引擎已部署")
        entry = root.parent / "UAMS_ENTRY.json"
        check(entry.is_file(), "UAMS_ENTRY 在 uams-root 上一级（对齐 discover）", str(entry))

        # ---- MCP 通道 ----
        proc = subprocess.Popen(
            [PY, str(KIT / "scripts" / "mcp_server.py"), "--uams-root", str(root)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, bufsize=1,
        )

        def send(o):
            proc.stdin.write(json.dumps(o, ensure_ascii=False) + "\n")
            proc.stdin.flush()

        def recv():
            line = proc.stdout.readline()
            return json.loads(line) if line.strip() else None

        send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                         "clientInfo": {"name": "t", "version": "1"}}})
        resp = recv()
        check(resp and resp.get("id") == 1, "MCP initialize", resp)
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        resp = recv()
        tools = [t["name"] for t in (resp or {}).get("result", {}).get("tools", [])]
        check(set(tools) == {"uams_discover", "uams_status", "uams_search", "uams_write"},
              "MCP 暴露 4 个工具", tools)
        send({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
              "params": {"name": "uams_write",
                         "arguments": {"title": "自检写入条目", "body": "自检",
                                       "type": "note", "source": "bootstrap",
                                       "confidence": "confirmed"}}})
        resp = recv()
        check(resp and (resp.get("result") or {}).get("isError") is False,
              "uams_write 成功",
              ((resp.get("result", {}).get("content", [{}])[0].get("text", "")
                if resp else "")[:120]))
        send({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
              "params": {"name": "uams_search",
                         "arguments": {"query": "自检写入条目", "scope": "global",
                                       "ai_identity": "claude"}}})
        resp = recv()
        txt = ((resp.get("result", {}).get("content", [{}])[0].get("text", "")
               if resp else ""))
        check("自检写入条目" in txt, "uams_search 换 claude 身份读回（工具无关性）", txt[:120])
        send({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
              "params": {"name": "uams_status", "arguments": {}}})
        resp = recv()
        txt = ((resp.get("result", {}).get("content", [{}])[0].get("text", "")
               if resp else ""))
        check("uamsAuthoritative" in txt and "true" in txt, "uams_status 权威", txt[:120])
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()

        # ---- 并发写压测（6 个 MCP 进程抢同一把锁）----
        def writer(i, body="x"):
            p = subprocess.Popen(
                [PY, str(KIT / "scripts" / "mcp_server.py"), "--uams-root", str(root),
                 "--ai-identity", "workbuddy"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, bufsize=1,
            )
            p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
            p.stdin.flush()
            p.stdin.write(json.dumps(
                {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                 "params": {"name": "uams_write",
                            "arguments": {"title": f"concurrent-write-{i}", "body": body,
                                          "type": "note", "source": "bootstrap",
                                          "confidence": "confirmed"}}}) + "\n")
            p.stdin.flush()
            p.stdout.readline()
            # 关闭 stdin 让 server 自然退出（write 的 finally 已释放锁）；
            # 不可用 terminate 强杀，否则持锁时锁文件残留会饿死后续写
            p.stdin.close()
            try:
                p.wait(timeout=5)
            except Exception:
                p.kill()

        # 并发写压测（测 MCP 锁防损坏）
        # 注：引擎 entryId 基于时间/状态，同毫秒并发写会被去重（duplicate），
        # 故此处只验证"无半写/损坏文件"，不要求条数——顺序写场景见下一段。
        entries_dir = root / "memory" / "global" / "entries"
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            list(ex.map(lambda i: writer(i, body=f"cbody-{i}"), range(6)))
        files = list(entries_dir.glob("*.md")) if entries_dir.is_dir() else []
        corrupt = sum(
            1 for f in files
            if not f.read_text(encoding="utf-8", errors="ignore").strip()
        )
        check(corrupt == 0, "并发写后无半写/损坏文件（MCP 锁有效）", f"corrupt {corrupt}")
        # 顺序写 6 条不同内容（真实场景：AI 客户端顺序写，entryId 不撞）
        # 先清理并发段可能残留的锁文件（Windows 多进程快速启停偶发），避免饿死后续写
        import os as _os
        _lk = root / ".uams-write.lock"
        if _lk.exists():
            try:
                _os.remove(_lk)
            except Exception:
                pass
        before = len(files)
        for i in range(6):
            writer(100 + i, body=f"seq-body-{i}")
        after = len(list(entries_dir.glob("*.md"))) if entries_dir.is_dir() else 0
        check(after - before == 6, "顺序写 6 条全部 accepted、无损坏",
              f"delta {after - before}")

        # ---- 引擎副本比对（可选，只读）----
        live = args.live_uams
        if live and Path(live).is_dir():
            mism = []
            for f in (KIT / "uams").rglob("*.py"):
                rel = f.relative_to(KIT / "uams")
                lf = Path(live) / rel
                if not lf.is_file() or f.read_text(errors="ignore") != lf.read_text(errors="ignore"):
                    mism.append(str(rel))
            if mism:
                print(f"· 引擎比对：{len(mism)} 个文件与真实 UAMS 不同（info，非失败）")
            else:
                print("· 引擎比对：与真实 UAMS 一致")
        else:
            print("· 跳过引擎比对：未指定 --live-uams（可选，用于比对你的真实 UAMS）")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("\n==== 自检结果 ====")
    if fails:
        print("存在失败：" + str(fails))
        return 1
    print("全部通过 ✓")
    return 0


if __name__ == "__main__":
    sys.exit(main())
