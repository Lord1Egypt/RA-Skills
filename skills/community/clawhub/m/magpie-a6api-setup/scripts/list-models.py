# -*- coding: utf-8 -*-
"""导出当前 Key 可见的模型清单到 models.txt / models.json。

用法：
    $env:A6API_KEY = 'sk-你的Key'
    python scripts/list-models.py
    python scripts/list-models.py --out models.txt --json models.json
"""
import argparse
import io
import json
import os
import re
import sys

from net_util import HttpError, default_headers, error_code, http_get, parse_json

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

VIDEO_RE = re.compile(r"(sora|veo|vidu|kling|seedance|hailuo|wan\d|video|t2v|i2v)", re.I)
IMAGE_RE = re.compile(r"(image|flux|banana|imagen|seedream|kolors|midjourney|diffusion|dall-?e|ideogram|recraft|imagine)", re.I)
EMBED_RE = re.compile(r"(embed)", re.I)


def classify(model_id):
    if EMBED_RE.search(model_id):
        return "embedding"
    if VIDEO_RE.search(model_id):
        return "video"
    if IMAGE_RE.search(model_id):
        return "image"
    return "chat"


def main():
    ap = argparse.ArgumentParser(description="导出当前 Key 可见的模型清单")
    ap.add_argument("--api-key", default=os.environ.get("A6API_KEY", ""), help="默认读环境变量 A6API_KEY")
    ap.add_argument("--base-url", default="https://a6api.cc/v1")
    ap.add_argument("--out", default="models.txt")
    ap.add_argument("--json", dest="json_file", default="models.json")
    args = ap.parse_args()

    if not args.api_key:
        print("没有 Key。先执行： $env:A6API_KEY = 'sk-你的Key'")
        return 1

    base = args.base_url.rstrip("/")
    try:
        status, raw, _ = http_get(base + "/models", headers=default_headers(args.api_key), timeout=30)
    except HttpError as exc:
        print("[失败] 拉清单失败：HTTP %s — %s" % (error_code(exc), exc.message))
        if error_code(exc) == 0:
            print("  检查网络/代理，或用环境变量 MAGPIE_SKILL_UA 换请求头后重试。")
        return 1

    data = parse_json(raw)
    models = data.get("data") if isinstance(data, dict) else None
    if not isinstance(models, list) or not models:
        print("[提示] 模型清单为空：可能是 Key 无权限、额度用完或平台临时维护。")
        print("  建议：① 去服务商控制台确认令牌状态；② 稍后重跑本脚本；③ 仍为空请联系服务商。")
        return 1

    rows = []
    for m in models:
        if isinstance(m, dict) and m.get("id"):
            mid = str(m["id"])
            rows.append({"id": mid, "type": classify(mid)})
    rows.sort(key=lambda r: (r["type"], r["id"]))

    with io.open(args.out, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(r["id"] + "\n")
    with io.open(args.json_file, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"source": base + "/models", "count": len(rows), "models": rows}, f, ensure_ascii=False, indent=2)

    print("[OK] 共 %d 个模型" % len(rows))
    counts = {}
    for r in rows:
        counts[r["type"]] = counts.get(r["type"], 0) + 1
    for k in sorted(counts):
        print("  %-10s %d" % (k, counts[k]))
    print("\n清单已写到：%s / %s" % (args.out, args.json_file))
    print("客户端里模型名要和上面一字不差（大小写、点、连字符都算）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
