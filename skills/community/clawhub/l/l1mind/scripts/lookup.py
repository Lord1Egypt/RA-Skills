#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""思考执行体系 · 单文件总控.html 只读查询工具（零依赖）。

数据源（按优先级）：
  1. --html 参数 / 环境变量 SZXT_HTML（显式指向的文件不存在会报错退出，不静默回退）
  2. 本技能 assets/ 下的快照副本（随包自带，与仓库根 index.html 同源）
stats / sync 首行打印「数据源：绝对路径 ｜ md5 前 8 位 ｜ 大小」。

命令：
  stats                                        总览统计
  search 关键词... [--l N] [--f K] [--d 域]     检索矩阵 + 卡库
  pool --f K [--l N] [--limit N]               锁定主用途列后的跨行候选池（03 STEP 1）
  card 名称或关键词                             解剖卡 23 格全文；无卡则输出矩阵条目
  versions                                     九档默认配置（V1–V9）
  sync --html <主文件>                          校验源文件后覆盖 assets 快照，打印前后 md5
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

SKILL_DIR = Path(__file__).resolve().parent.parent
ASSET_HTML = SKILL_DIR / "assets" / "思考执行体系·单文件总控.html"

LAYERS = {
    1: "元层 · 范式（凭什么相信）",
    2: "判断层 · 心智模型（怎么想）",
    3: "结构层 · 框架（怎么摆开）",
    4: "流程层 · 方法（按什么顺序做）",
    5: "算式层 · 模型（怎么算得出数）",
    6: "操作层 · 清单与动作（现在做什么）",
}
FUNCS = ["解释", "拆解", "生成", "选择", "防错", "警示"]
LABELS = [
    "解决什么问题", "不解决什么问题", "前提条件", "触发条件", "资源条件",
    "边界条件", "失效条件", "输入", "核心结构 / 步骤 / 变量", "输出",
    "语义含义", "推论含义", "隐含假设", "价值含义", "使用成本",
    "可组合性", "优势", "局限 / 常见误用", "检验标准",
]


def md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pick_html(arg=None, cmd=None):
    """返回 (路径, 来源标签)。显式给出的路径不存在即报错退出，不静默回退快照。"""
    if arg:
        p = Path(arg)
        if not p.is_file():
            sys.exit("--html 指向的文件不存在：%s" % p.resolve())
        return p, "--html"
    env = os.environ.get("SZXT_HTML")
    if env:
        p = Path(env)
        if not p.is_file():
            sys.exit("SZXT_HTML 指向的文件不存在：%s" % p.resolve())
        return p, "SZXT_HTML"
    if cmd == "sync":
        sys.exit("sync 需要源文件：先用 --html 指向主文件（例：python scripts/lookup.py --html index.html sync）")
    if not ASSET_HTML.is_file():
        sys.exit("找不到随包快照：%s（先运行 sync，或用 --html 指定）" % ASSET_HTML)
    return ASSET_HTML, "随包快照"


def source_line(path, label):
    st = path.stat()
    print("数据源：%s ｜ md5 %s ｜ %d B ｜ 来源：%s" % (path.resolve(), md5_of(path)[:8], st.st_size, label))


def validate(args):
    if getattr(args, "l", None) is not None and not 1 <= args.l <= 6:
        sys.exit("--l 只能是 1–6")
    if getattr(args, "f", None) is not None and not 0 <= args.f <= 5:
        sys.exit("--f 只能是 0–5（0 解释 / 1 拆解 / 2 生成 / 3 选择 / 4 防错 / 5 警示）")
    if getattr(args, "limit", None) is not None and args.limit < 0:
        sys.exit("--limit 不能为负数（0 表示不截断）")


def load(path):
    text = path.read_text(encoding="utf-8")
    i1 = text.find("const DATA = [")
    if i1 < 0:
        sys.exit("文件里找不到矩阵 DATA（const DATA = [）")
    a = i1 + len("const DATA = ")
    b = text.find("];", a) + 1
    matrix = json.loads(text[a:b])
    i2 = text.find("const DATA = [", a)
    if i2 < 0:
        sys.exit("文件里找不到卡库 DATA")
    a2 = i2 + len("const DATA = ")
    b2 = text.find("];", a2) + 1
    card_list = json.loads(text[a2:b2])
    cards = {c["n"]: c for c in card_list}
    return text, matrix, cards


def layer_of(c):
    x = c.get("x") or []
    return "主 L%d" % c["l"] + (" · 兼 " + "/".join("L%d" % k for k in x) if x else "")


def funcs_of(m):
    return "/".join(FUNCS[k] for k in m.get("f", []) if 0 <= k < len(FUNCS))


def card_fields(c):
    parts = c["v"].split("\u0001")[1:]
    out = {}
    for i, lab in enumerate(LABELS):
        seg = parts[i] if i < len(parts) else ""
        pre = lab + ":"
        out[lab] = seg[len(pre):] if seg.startswith(pre) else seg
    return out


def cmd_stats(text, matrix, cards):
    xcnt = sum(1 for m in matrix if m.get("x"))
    domains = sorted({m["d"].split("·")[0] for m in matrix})
    print("矩阵条目：%d ｜ 带 x 跨层：%d ｜ 主领域：%d ｜ 解剖卡：%d" % (len(matrix), xcnt, len(domains), len(cards)))
    print("\n各层（主层）条目数 / 其中有卡：")
    for l in range(1, 7):
        n = sum(1 for m in matrix if m["l"] == l)
        c = sum(1 for m in matrix if m["l"] == l and m["n"] in cards)
        print("  L%d %-22s %4d / %3d" % (l, LAYERS[l], n, c))
    print("\n各用途列（含兼挂）条目数：")
    for k, fn in enumerate(FUNCS):
        n = sum(1 for m in matrix if k in m["f"])
        c = sum(1 for n_ in cards.values() if k in n_["f"])
        print("  %d %s  %4d（有卡 %d）" % (k, fn, n, c))
    print("\n6 层 × 6 用 分布（条目 / 有卡）：")
    for l in range(1, 7):
        row = []
        for k in range(6):
            n = sum(1 for m in matrix if m["l"] == l and k in m["f"])
            c = sum(1 for m in cards.values() if m["l"] == l and k in m["f"])
            row.append("%d/%d" % (n, c))
        print("  L%d  " % l + "  ".join("%9s" % x for x in row))
    kinds = {}
    for c in cards.values():
        kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
    print("\n卡库 kind 分布：")
    for k, v in sorted(kinds.items(), key=lambda kv: -kv[1]):
        print("  %-22s %d" % (k, v))


def cmd_search(matrix, cards, args):
    q = " ".join(args.q).strip().lower()
    tokens = [t for t in q.split() if t]
    hits = []
    for m in matrix:
        if args.l is not None and m["l"] != args.l:
            continue
        if args.f is not None and args.f not in m["f"]:
            continue
        if args.d and not m["d"].startswith(args.d):
            continue
        c = cards.get(m["n"])
        name = m["n"].lower()
        s = m.get("s", "").lower()
        d = m["d"].lower()
        cdef = (c["def"].lower() if c else "")
        cv = (c["v"].lower().replace("\u0001", " ") if c else "")
        hay = " ".join([name, s, d, cdef, cv])
        if tokens and not all(t in hay for t in tokens):
            continue
        score = 0
        if name == q:
            score = 100
        elif q and q in name:
            score = 60
        elif q and q in cdef:
            score = 45
        elif q and (q in s or q in d):
            score = 30
        elif q and q in cv:
            score = 10
        hits.append((score, m["l"], m["n"], m, c))
    hits.sort(key=lambda t: (-t[0], t[1], t[2]))
    total = len(hits)
    lim = args.limit if args.limit and args.limit > 0 else total
    print("命中 %d 条（显示前 %d 条）" % (total, min(lim, total)))
    for score, l, _, m, c in hits[:lim]:
        tag = "★" if c else "·"
        x = ("｜兼 L" + "/L".join(str(k) for k in m["x"])) if m.get("x") else ""
        print("%s [L%d｜%s｜%s%s] %s" % (tag, m["l"], funcs_of(m), m["d"], x, m["n"]))
        print("    %s" % m.get("s", ""))
        if c and score >= 45:
            print("    卡：%s" % c["def"])


def cmd_pool(matrix, cards, args):
    rows = [m for m in matrix if args.f in m["f"] and (args.l is None or m["l"] == args.l)]
    print("锁定主用途列【%s】%s：跨行候选 %d 条（★=有解剖卡）" % (
        FUNCS[args.f], ("· 仅 L%d" % args.l) if args.l else "· 全部 6 层", len(rows)))
    lim = args.limit if args.limit and args.limit > 0 else len(rows)
    shown = 0
    for l in range(1, 7):
        if args.l is not None and l != args.l:
            continue
        sub = [m for m in rows if m["l"] == l]
        if not sub:
            continue
        print("\nL%d %s（%d）" % (l, LAYERS[l], len(sub)))
        for m in sub:
            if shown >= lim:
                print("  …（已截断，--limit 0 看全部）")
                return
            tag = "★" if m["n"] in cards else " "
            x = (" 兼 L" + "/L".join(str(k) for k in m["x"])) if m.get("x") else ""
            print("  %s %s｜%s%s｜%s" % (tag, m["n"], m["d"], x, m.get("s", "")))
            shown += 1


def cmd_card(matrix, cards, args):
    q = " ".join(args.name).strip()
    mm = {m["n"]: m for m in matrix}
    if q in mm:
        m = mm[q]
        c = cards.get(q)
        print("# %s" % q)
        print("- 矩阵：L%d %s ｜ 用途列：%s ｜ 领域：%s ｜ 跨层：%s ｜ 有解剖卡：%s" % (
            m["l"], LAYERS[m["l"]], funcs_of(m), m["d"],
            ("、".join("L%d" % k for k in m["x"]) if m.get("x") else "无"),
            "是" if c else "否"))
        print("- 摘要：%s" % m.get("s", ""))
        if not c:
            print("\n（该条在矩阵里没有解剖卡；按卡库页的「六步过检」通用顺序现场过检即可。）")
            return
        print("- 一句话定义：%s" % c["def"])
        print("- 类型：%s" % c["kindFull"])
        print("- 层级锚点：%s" % layer_of(c))
        print("- 用途列：%s" % "、".join(FUNCS[k] for k in c["f"]))
        f = card_fields(c)
        for lab in LABELS:
            print("- %s：%s" % (lab, f.get(lab, "")))
        return
    ql = q.lower()
    hits = [m for m in matrix if ql in m["n"].lower()]
    if not hits:
        hits = [m for m in matrix if ql in (m.get("s", "") + m["d"]).lower()]
    if not hits:
        print("矩阵里没有匹配「%s」的条目。" % q)
        return
    print("没有同名条目；相近候选 %d 条（用完整名再查）：" % len(hits))
    for m in hits[:20]:
        print("  %s%s" % ("★ " if m["n"] in cards else "  ", m["n"]))


def cmd_versions(text):
    i = text.find(" modes:[")
    if i < 0:
        sys.exit("找不到九档配置")
    chunk = text[i:i + 6000]
    pat = re.compile(r'\{code:"(V\d+)",name:"([^"]+)",opt:"([^"]+)",div:"([^"]+)",budget:"([^"]+)",gate:"([^"]+)"\}')
    for m in pat.finditer(chunk):
        print("%s %s ｜ 主优化：%s ｜ 发散：%s ｜ 预算：%s ｜ 门：%s" % m.groups())


def cmd_sync(src):
    if src.resolve() == ASSET_HTML.resolve():
        sys.exit("源文件就是 assets 快照本身，无需同步：%s" % src.resolve())
    raw = src.read_text(encoding="utf-8", errors="ignore")
    if "const DATA = [" not in raw:
        sys.exit("拒绝同步：源文件里找不到矩阵 DATA（const DATA = [）：%s" % src.resolve())
    old = md5_of(ASSET_HTML) if ASSET_HTML.is_file() else "(无)"
    ASSET_HTML.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, ASSET_HTML)
    new, src_md5 = md5_of(ASSET_HTML), md5_of(src)
    print("数据源：%s ｜ md5 %s ｜ %d B ｜ 来源：sync 源文件" % (src.resolve(), src_md5[:8], src.stat().st_size))
    print("已同步快照：%s → %s" % (src.resolve(), ASSET_HTML.resolve()))
    print("快照 md5：%s → %s ｜ 与源一致：%s" % (old, new, "是" if new == src_md5 else "否"))
    if new != src_md5:
        sys.exit("同步后快照 md5 与源不一致，请检查磁盘。")


def main():
    p = argparse.ArgumentParser(description="思考执行体系·单文件总控 查询工具")
    p.add_argument("--html", default=None, help="总控 HTML 路径（不指定读随包快照；指定的文件不存在会报错退出）")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("stats")

    ps = sub.add_parser("search")
    ps.add_argument("q", nargs="+")
    ps.add_argument("--l", type=int, default=None)
    ps.add_argument("--f", type=int, default=None)
    ps.add_argument("--d", default=None)
    ps.add_argument("--limit", type=int, default=15)

    pp = sub.add_parser("pool")
    pp.add_argument("--f", type=int, required=True)
    pp.add_argument("--l", type=int, default=None)
    pp.add_argument("--limit", type=int, default=60)

    pc = sub.add_parser("card")
    pc.add_argument("name", nargs="+")

    sub.add_parser("versions")
    sub.add_parser("sync")

    args = p.parse_args()
    validate(args)
    path, label = pick_html(args.html, args.cmd)
    if args.cmd == "sync":
        cmd_sync(path)
        return
    text, matrix, cards = load(path)
    if args.cmd == "stats":
        source_line(path, label)
        cmd_stats(text, matrix, cards)
    elif args.cmd == "search":
        cmd_search(matrix, cards, args)
    elif args.cmd == "pool":
        cmd_pool(matrix, cards, args)
    elif args.cmd == "card":
        cmd_card(matrix, cards, args)
    elif args.cmd == "versions":
        cmd_versions(text)


if __name__ == "__main__":
    main()
