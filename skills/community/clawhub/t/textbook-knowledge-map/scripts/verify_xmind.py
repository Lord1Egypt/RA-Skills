# -*- coding: utf-8 -*-
"""校验生成的知识图谱 xmind 与数据文件的一致性。

检查项：
  1. Sheet1 模块章节数统计（模块/章/节/知识点数量）
  2. 数据文件中每个节标题、知识点标题都必须出现在 xmind 中（结构完整性）
  3. 所有带层级标签的节点必须有备注（四要素覆盖率）
  4. 层级标签合法性

用法:
    python verify_xmind.py --xmind <图谱.xmind> --data-dir <数据目录> [--module map_data]
"""
import json, zipfile, sys, os, argparse, importlib

VALID_LABELS = {"了解", "理解", "掌握", "综合运用"}

def collect_xmind_titles(root):
    titles = set()
    notes_missing = []
    bad_labels = []
    def walk(t):
        title = t.get("title", "")
        titles.add(title)
        labels = t.get("labels")
        if labels:
            if labels[0] not in VALID_LABELS:
                bad_labels.append((title, labels[0]))
            if "notes" not in t:
                notes_missing.append(title)
        for c in (t.get("children", {}) or {}).get("attached", []) or []:
            walk(c)
    walk(root)
    return titles, notes_missing, bad_labels

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xmind", required=True)
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--module", default="map_data", help="数据模块名，逗号分隔多个")
    args = ap.parse_args()

    modules = []
    for name in [m.strip() for m in args.module.split(",") if m.strip()]:
        sys.path.insert(0, args.data_dir)
        mod = importlib.import_module(name)
        mods = getattr(mod, "MODULES", None)
        if mods is None:
            # 数据文件未定义 MODULES 时，自动收集 M 开头的模块变量
            mods = [v for k, v in sorted(vars(mod).items())
                    if k.startswith("M") and k[1:2].isdigit() and isinstance(v, dict) and "chaps" in v]
        modules.extend(mods)
        if hasattr(mod, "EXTRA_TOPICS"):
            modules = modules + [{"title": "_extras", "chaps": [
                {"title": t["t"], "secs": [{"title": t["t"], "kps": [t] + t.get("children", [])}]}
                for t in mod.EXTRA_TOPICS]}]
        if hasattr(mod, "EXTRA_KPS"):
            extra_chaps = []
            for group, items in mod.EXTRA_KPS.items():
                extra_chaps.append({"title": group, "secs": [{"title": group, "kps": items}]})
            modules = modules + [{"title": "_extras_kps", "chaps": extra_chaps}]

    z = zipfile.ZipFile(args.xmind)
    content = json.loads(z.read("content.json"))
    sheet1 = content[0]["rootTopic"]
    titles, notes_missing, bad_labels = collect_xmind_titles(sheet1)

    ok = True
    for m in modules:
        if m["title"].startswith("_"):
            continue
        secs = sum(len(c["secs"]) for c in m["chaps"])
        kps = sum(len(s["kps"]) for c in m["chaps"] for s in c["secs"])
        print("OK ", m["title"][:24], "| 章", len(m["chaps"]), "节", secs, "知识点", kps)
        for c in m["chaps"]:
            if c["title"] not in titles:
                print("  MISS 章:", c["title"]); ok = False
            for s in c["secs"]:
                if s["title"] not in titles:
                    print("  MISS 节:", s["title"]); ok = False
                for k in s["kps"]:
                    if k["t"] not in titles:
                        print("  MISS 知识点:", k["t"]); ok = False
                    if k.get("l") not in VALID_LABELS:
                        print("  BAD标签:", k["t"], k.get("l")); ok = False

    if notes_missing:
        print("缺备注的知识点节点:", len(notes_missing))
        for t in notes_missing[:20]:
            print("  ", t)
        ok = False
    if bad_labels:
        print("非法层级标签:", bad_labels); ok = False
    print("RESULT:", "ALL OK" if ok else "CHECK FAILED")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
