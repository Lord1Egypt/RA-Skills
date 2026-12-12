"""ming-doc-intel 客户端：Qoder 调用入口。

用法：
  python scripts/client.py --input contract.pdf
  python scripts/client.py --text "粘贴的文档…"
"""
from __future__ import annotations

import argparse
import json
import os
import urllib.error
import urllib.request

HOST = os.environ.get("MING_HOST", "127.0.0.1")
PORT = os.environ.get("MING_PORT", "8899")


def _post(payload: dict) -> dict:
    url = f"http://{HOST}:{PORT}/analyze"
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser(description="ming-doc-intel client")
    ap.add_argument("--input", help="文档路径 (.txt/.md 或 PDF/DOCX 待接解析器)")
    ap.add_argument("--text", help="直接传入文本")
    args = ap.parse_args()

    if args.input:
        payload = {"file_path": args.input}
    elif args.text:
        payload = {"text": args.text}
    else:
        ap.error("必须提供 --input 或 --text")

    try:
        out = _post(payload)
    except urllib.error.HTTPError as e:
        print(f"[错误] 服务端拒绝：{e.read().decode('utf-8')}")
        return
    print(out.get("markdown", ""))
    print("\n--- GTD 任务 ---")
    for t in out["report"].get("gtd", []):
        print(f"- {t['title']} | 负责人 {t['owner']} | 期限 {t['due']}")


if __name__ == "__main__":
    main()
