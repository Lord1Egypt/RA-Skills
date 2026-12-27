# -*- coding: utf-8 -*-
"""learn_guards.py — 术语守卫自学习（v2.2.0）。

把「这次扫描误报了这个词」变成一条可复用的守卫，存进 scripts/user_guards.json，
之后每次 scan 自动生效——不再需要手改 patterns_*.json（升级会被覆盖）。

守卫语义与内置 term_guards 完全一致：命中词左右 ~30 字符窗口里出现任一
allow_before/allow_after 上下文词 → 该次命中豁免（正当用法不扣分）。

用法:
    python scripts/learn_guards.py add 沉淀 --before "化学,析出" --after "反应,物"
    python scripts/learn_guards.py from-text 沉淀 误报样本.txt   # 从真实语料自动提取上下文
    python scripts/learn_guards.py list
    python scripts/learn_guards.py remove 沉淀
    python scripts/learn_guards.py test "免疫复合物在管底形成大量沉淀反应后离心"

退出码: 0 成功 | 2 用法/文件错误
"""

import argparse
import json
import os
import re
import sys
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hxt_core

GUARDS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "user_guards.json")


def load_store():
    if not os.path.exists(GUARDS_PATH):
        return {"_meta": {}, "term_guards": []}
    with open(GUARDS_PATH, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data.get("term_guards", []), list):
        raise ValueError("user_guards.json 结构损坏：term_guards 不是列表——"
                         "请删除该文件后重建，或用 list 检查当前内容")
    return data


def save_store(data):
    data.setdefault("_meta", {})
    data["_meta"]["updated"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    data["_meta"]["note"] = "learn_guards.py 生成；语义同 term_guards，lang 缺省=中英都生效"
    tmp = GUARDS_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, GUARDS_PATH)


def detect_term_lang(term):
    return "zh" if re.search(r"[\u4e00-\u9fff]", term) else "en"


def extract_context(text, term, n_each=6):
    """从真实语料里取 term 每次出现位置的上下文词。

    中文：左右各取 n_each 字连续片段去标点（guard_hit 对中文按子串锚定）。
    英文（v2.2.1 修）：在 ±30 字符窗内按词切——guard_hit 的上下文窗口保留
    空格，若把空白剥掉会学出永不触发的「死守卫」。
    返回 (before_list, after_list)。"""
    before, after = [], []
    pat = re.escape(term)
    flags = 0 if re.search(r"[\u4e00-\u9fff]", term) else re.IGNORECASE
    is_zh = bool(re.search(r"[\u4e00-\u9fff]", term))
    for m in re.finditer(pat, text, flags):
        s, e = m.span()
        if is_zh:
            b = re.sub(r"[\s，。、；：！？「」（）(),.:;!?\"']+", "",
                       text[max(0, s - n_each):s])
            a = re.sub(r"[\s，。、；：！？「」（）(),.:;!?\"']+", "", text[e:e + n_each])
            if b:
                before.append(b)
            if a:
                after.append(a)
        else:
            wb = re.findall(r"[A-Za-z][A-Za-z\-']*", text[max(0, s - 30):s])
            wa = re.findall(r"[A-Za-z][A-Za-z\-']*", text[e:e + 30])
            before.extend(w.lower() for w in wb[-3:])
            after.extend(w.lower() for w in wa[:3])
    # 去重保序，各留 8 个
    return list(dict.fromkeys(before))[:8], list(dict.fromkeys(after))[:8]


def _validate_payload(data):
    """五键 schema 校验正本（v5.56.0 抽出共享）：返回 (problems, counts)。
    validate 命令与 import 供应链闸共用——坏格式交换文件绝不入库。"""
    _KEYS = ("vocabulary", "ai_freq_vocab", "term_guards",
             "auto_fixes", "aggressive_fixes")
    problems, counts = [], {}
    for key in _KEYS:
        items = data.get(key)
        if items is None:
            continue
        if not isinstance(items, list):
            problems.append("%s 须为数组" % key)
            continue
        counts[key] = len(items)
        for it in items:
            if not isinstance(it, dict):
                problems.append("%s 含非对象条目" % key)
            elif key in ("vocabulary", "ai_freq_vocab") and not it.get("w"):
                problems.append("%s 条目缺 w 字段" % key)
            elif key == "term_guards" and not (it.get("term") or it.get("when")):
                problems.append("term_guards 条目缺 term 字段")
            elif key in ("auto_fixes", "aggressive_fixes") and not (it.get("pattern") and it.get("replacement") is not None):
                problems.append("%s 条目缺 pattern/replacement" % key)
    return problems, counts


def main():
    ap = argparse.ArgumentParser(
        description="术语守卫自学习：误报 → 可复用守卫（存 user_guards.json）")
    ap.add_argument("--version", action="version",
                    version="%(prog)s " + hxt_core.__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_add = sub.add_parser("add", help="手工添加守卫：add 术语 --before 词1,词2 --after 词3,词4")
    p_add.add_argument("term")
    p_add.add_argument("--before", default="", help="允许的前文，逗号分隔")
    p_add.add_argument("--after", default="", help="允许的后文，逗号分隔")
    p_add.add_argument("--lang", choices=["zh", "en"], default=None,
                       help="守卫生效词库（缺省=自动：含汉字 zh，否则 en）")

    p_ctx = sub.add_parser("from-text", help="从真实语料自动提取上下文：from-text 术语 样本文件")
    p_ctx.add_argument("term")
    p_ctx.add_argument("sample", help="含该术语正当用法的 .txt/.md 样本")
    p_ctx.add_argument("--lang", choices=["zh", "en"], default=None)

    sub.add_parser("list", help="列出现有用户守卫")
    p_val = sub.add_parser("validate", help="校验守卫/外挂词表 JSON 的 schema（v5.21.0，HR3 配套）")
    p_val.add_argument("file", nargs="?", default="",
                       help="待校验 JSON（缺省=scripts/user_guards.json）；接受 term_guards/"
                            "vocabulary/ai_freq_vocab/auto_fixes/aggressive_fixes 同名键")
    p_val.add_argument("--template", action="store_true",
                       help="输出 HR3 共享词表最小模板（可直接作 --lexicon 外挂文件）")
    p_val.add_argument("--allow-list", action="store_true", dest="allow_list",
                       help="把 file 当豁免清单文本校验（每行一词或 re: 前缀正则；# 注释）——"
                            "verify --allow-list 同款格式，发布/共享前预检")

    p_rm = sub.add_parser("remove", help="删除守卫：remove 术语")
    p_rm.add_argument("term")

    p_t = sub.add_parser("test", help="验证守卫效果：test \"样本文本\"")

    p_exp = sub.add_parser("export", help="导出守卫库到 JSON 文件（多项目/多机共享）："
                                          "export 导出文件.json")
    p_exp.add_argument("out", help="导出目标 .json 路径")

    p_imp = sub.add_parser("import", help="从 JSON 导入守卫（合并策略=术语级去重："
                                          "同术语已存在则跳过并计数，新术语追加）:"
                                          "import 导出文件.json")
    p_imp.add_argument("src", help="导入源 .json 路径")
    p_imp.add_argument("--dry-run", action="store_true",
                       help="只统计将导入的条数，不写库")
    p_t.add_argument("text")

    p_diff = sub.add_parser("diff", help="对比两份守卫/外挂词表（v5.23.0，HR3 配套）："
                                        "diff A.json B.json——输出新增/删除/变更三段")
    p_diff.add_argument("a", help="基线词表 JSON")
    p_diff.add_argument("b", help="对比词表 JSON")
    p_diff.add_argument("--summary", action="store_true",
                        help="单行速览（v5.43.0）：A→B +新增/-删除/~变更 计数（管线/CI 快消费）")
    p_diff.add_argument("--json", action="store_true", dest="as_json",
                        help="机器可读（added/removed/changed 三结构）")

    args = ap.parse_args()

    # ── diff（v5.23.0，HR3 配套）：两份守卫/外挂词表的术语级对比 ──
    if args.cmd == "diff":
        _KEY_SPEC = (("term_guards", "term"), ("vocabulary", "w"), ("ai_freq_vocab", "w"),
                     ("auto_fixes", "pattern"), ("aggressive_fixes", "pattern"))

        def _load_lex(path):
            if not os.path.exists(path):
                print("文件不存在: %s" % path, file=sys.stderr)
                sys.exit(2)
            try:
                with open(path, encoding="utf-8") as f:
                    d = json.load(f)
            except ValueError as e:
                print("JSON 不可解析（%s）: %s" % (path, e), file=sys.stderr)
                sys.exit(2)
            if not isinstance(d, dict):
                print("顶层须为 JSON 对象: %s" % path, file=sys.stderr)
                sys.exit(2)
            return d

        def _index(items, keyfield):
            out = {}
            for it in items or []:
                if isinstance(it, dict):
                    k = it.get(keyfield)
                    if k:
                        out[str(k)] = it
                else:
                    out[str(it)] = {"_raw": it}
            return out

        da, db = _load_lex(args.a), _load_lex(args.b)
        added, removed, changed = {}, {}, {}
        for key, kf in _KEY_SPEC:
            ia, ib = _index(da.get(key), kf), _index(db.get(key), kf)
            add = sorted(set(ib) - set(ia))
            rem = sorted(set(ia) - set(ib))
            chg = sorted(k for k in set(ia) & set(ib) if ia[k] != ib[k])
            if add:
                added[key] = [ib[k] for k in add]
            if rem:
                removed[key] = [ia[k] for k in rem]
            if chg:
                changed[key] = [{"key": k, "a": ia[k], "b": ib[k]} for k in chg]
        n_change = sum(len(v) for v in (added, removed, changed))
        if getattr(args, "summary", False):
            n_add = sum(len(x) for x in added.values())
            n_rem = sum(len(x) for x in removed.values())
            n_chg = sum(len(x) for x in changed.values())
            print("DIFF %s→%s: +%d/-%d/~%d（共 %d 处差异）"
                  % (os.path.basename(args.a), os.path.basename(args.b),
                     n_add, n_rem, n_chg, n_change))
            return
        if args.as_json:
            print(json.dumps({"diff": n_change, "added": added,
                              "removed": removed, "changed": changed},
                             ensure_ascii=False, indent=1))
        else:
            print("词表对比: A=%s → B=%s" % (args.a, args.b))
            if not n_change:
                print("两份词表一致（五键逐条相等）。")
            for key, kf in _KEY_SPEC:
                if key in added:
                    print("+ %s 新增 %d 条: %s" % (key, len(added[key]),
                          "、".join(str(x.get(kf, x.get("_raw"))) for x in added[key][:12])))
                if key in removed:
                    print("- %s 删除 %d 条: %s" % (key, len(removed[key]),
                          "、".join(str(x.get(kf, x.get("_raw"))) for x in removed[key][:12])))
                if key in changed:
                    print("~ %s 变更 %d 条: %s" % (key, len(changed[key]),
                          "、".join(c["key"] for c in changed[key][:12])))
        return

    # ── validate --allow-list（v5.26.0）：豁免清单文本预检 ──
    if args.cmd == "validate" and getattr(args, "allow_list", False):
        target = args.file or ""
        if not target:
            print("错误: validate --allow-list 需要清单路径（validate 清单.txt --allow-list）",
                  file=sys.stderr)
            sys.exit(2)
        if not os.path.exists(target):
            print("文件不存在: %s" % target, file=sys.stderr)
            sys.exit(2)
        problems, n_plain, n_regex = [], 0, 0
        with open(target, encoding="utf-8") as f:
            for ln_no, raw in enumerate(f, 1):
                w = raw.strip()
                if not w or w.startswith("#"):
                    continue
                if len(w) > 120:
                    problems.append("L%d 行超 120 字符（疑似误粘整句）: %s…" % (ln_no, w[:40]))
                    continue
                if w.startswith("re:"):
                    try:
                        re.compile(w[3:])
                        n_regex += 1
                    except re.error as pe:
                        problems.append("L%d 坏正则 %r（%s）" % (ln_no, w[3:30], pe))
                else:
                    n_plain += 1
        if problems:
            print("VALIDATE FAIL（%d 项）:" % len(problems), file=sys.stderr)
            for pp in problems:
                print("  -", pp, file=sys.stderr)
            sys.exit(1)
        print("VALIDATE OK：豁免清单 %s（纯词 %d 项 / re: 正则 %d 条；"
              "运行时 verify --allow-list 同款语义）" % (target, n_plain, n_regex))
        return

    # ── validate（v5.21.0，HR3 配套）：守卫/外挂词表 schema 校验 + 共享模板输出 ──
    if args.cmd == "validate":
        if getattr(args, "template", False):
            tpl = {
                "vocabulary": [{"w": "示例黑话", "alt": "规范说法", "weight": 1.0, "fam": "custom"}],
                "ai_freq_vocab": [{"w": "示例高频词", "alt": "…", "fam": "custom"}],
                "term_guards": [{"term": "示例术语", "allow_before": ["正当搭配"], "allow_after": []}],
                "auto_fixes": [{"pattern": "示例正则", "replacement": "替换", "note": "说明"}],
            }
            print(json.dumps(tpl, ensure_ascii=False, indent=1))
            print("（保存为 JSON 后可作 --lexicon 外挂文件/共享词表——schema 与内置词表同名键）",
                  file=sys.stderr)
            return
        target = args.file or os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                           "user_guards.json")
        if not os.path.exists(target):
            print("文件不存在: %s（validate 缺省校验 scripts/user_guards.json）" % target,
                  file=sys.stderr)
            sys.exit(2)
        try:
            with open(target, encoding="utf-8") as f:
                data = json.load(f)
        except ValueError as e:
            print("FAIL: JSON 不可解析（%s）" % e, file=sys.stderr)
            sys.exit(1)
        if not isinstance(data, dict):
            print("FAIL: 顶层须为 JSON 对象", file=sys.stderr)
            sys.exit(1)
        problems, counts = _validate_payload(data)
        if problems:
            print("VALIDATE FAIL（%d 项）:" % len(problems), file=sys.stderr)
            for pp in problems:
                print("  -", pp, file=sys.stderr)
            sys.exit(1)
        print("VALIDATE OK：%s" % " · ".join("%s=%d" % kv for kv in counts.items()))
        return

    try:
        if args.cmd == "add":
            if not args.before and not args.after:
                print("至少提供 --before 或 --after 之一（纯 term 无上下文等于永不豁免）",
                      file=sys.stderr)
                sys.exit(2)
            data = load_store()
            g = {"term": args.term,
                 "allow_before": [w.strip() for w in args.before.split(",") if w.strip()],
                 "allow_after": [w.strip() for w in args.after.split(",") if w.strip()],
                 "lang": args.lang or detect_term_lang(args.term)}
            data["term_guards"] = [x for x in data.get("term_guards", [])
                                   if x.get("term") != args.term]
            data["term_guards"].append(g)
            save_store(data)
            print("已保存守卫：%s（lang=%s，前文 %d 项 / 后文 %d 项）"
                  % (args.term, g["lang"], len(g["allow_before"]), len(g["allow_after"])))
            print("立即生效：下次 scan 自动豁免这些上下文下的命中。")

        elif args.cmd == "from-text":
            text = hxt_core.read_text(args.sample)
            before, after = extract_context(text, args.term)
            if not before and not after:
                print("样本中未找到「%s」的出现——请确认样本含该词的正当用法" % args.term,
                      file=sys.stderr)
                sys.exit(2)
            data = load_store()
            g = {"term": args.term, "allow_before": before, "allow_after": after,
                 "lang": args.lang or detect_term_lang(args.term)}
            data["term_guards"] = [x for x in data.get("term_guards", [])
                                   if x.get("term") != args.term]
            data["term_guards"].append(g)
            save_store(data)
            print("已从样本提取并保存守卫：%s（lang=%s）" % (args.term, g["lang"]))
            print("  前文:", ", ".join(before) or "（无）")
            print("  后文:", ", ".join(after) or "（无）")
            print("提醒：自动提取的上下文来自这份样本，若样本外的正当用法仍被误报，"
                  "用 add 补充或用 test 验证。")

        elif args.cmd == "list":
            data = load_store()
            gs = data.get("term_guards", [])
            if not gs:
                print("（无用户守卫——用 add / from-text 添加）")
                return
            print("用户守卫 %d 条（%s）：" % (len(gs), GUARDS_PATH))
            for g in gs:
                print("  %-12s lang=%-3s 前:[%s] 后:[%s]"
                      % (g.get("term", "?"), g.get("lang", "-"),
                         ",".join(g.get("allow_before", [])) or "-",
                         ",".join(g.get("allow_after", [])) or "-"))

        elif args.cmd == "remove":
            data = load_store()
            n0 = len(data.get("term_guards", []))
            data["term_guards"] = [x for x in data.get("term_guards", [])
                                   if x.get("term") != args.term]
            if len(data["term_guards"]) == n0:
                print("未找到术语「%s」的守卫" % args.term, file=sys.stderr)
                sys.exit(2)
            save_store(data)
            print("已删除守卫：%s" % args.term)

        elif args.cmd == "test":
            hxt_core.clear_pattern_cache()
            text = args.text
            r_after = hxt_core.scan(text)
            print("扫描结果：score=%s level=%s" % (r_after["score"], r_after["level"]))
            if r_after["guards_applied"]:
                for g in r_after["guards_applied"]:
                    print("  豁免：命中「%s」← 守卫「%s」" % (g["hit"], g["guard"]))
            else:
                print("  本次扫描无守卫豁免记录——若该词仍被计分，说明上下文不在守卫窗口内，"
                      "用 add 补充更精确的前/后文。")
            for cid, c in r_after["categories"].items():
                if c["count"]:
                    print("  [%s] ×%d %s" % (cid, c["count"], c["label"]))
    except (OSError, ValueError) as e:
        print("错误: %s" % e, file=sys.stderr)
        sys.exit(2)


    if args.cmd == "export":
        data = load_store()
        guards = data.get("term_guards", [])
        import datetime as _dt
        out_obj = {"_meta": {"exported_by": "learn_guards export",
                             "version": hxt_core.__version__,
                             "lib_version": hxt_core.__version__,
                             "updated_at": _dt.datetime.now().strftime("%Y-%m-%d"),
                             "count": len(guards)},
                   "term_guards": guards}
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(out_obj, f, ensure_ascii=False, indent=1)
        print("已导出 %d 条守卫 → %s" % (len(guards), args.out))
        return

    if args.cmd == "import":
        with open(args.src, encoding="utf-8") as f:
            src = json.load(f)
        # v5.56.0：导入前先过五键 schema（共享词表供应链闸——坏格式绝不入库），
        # 并回显来源代际（_meta.lib_version/version），缺代际戳给提示不拒绝。
        _vprobs, _vcounts = _validate_payload(src)
        if _vprobs:
            print("错误: 导入文件未过 schema 校验（%d 项）——先跑 learn_guards validate"
                  % len(_vprobs), file=sys.stderr)
            for _p in _vprobs[:5]:
                print("  -", _p, file=sys.stderr)
            sys.exit(2)
        _src_meta = src.get("_meta") or {}
        _src_ver = _src_meta.get("lib_version") or _src_meta.get("version")
        if _src_ver:
            print("[来源] 交换文件代际 %s（当前引擎 %s）" % (_src_ver, hxt_core.__version__))
        else:
            print("[提示] 交换文件缺 _meta 代际戳（v5.56 起导出自带）——继续导入")
        incoming = src.get("term_guards", [])
        if not isinstance(incoming, list):
            hxt_core.fail("导入文件结构损坏：term_guards 不是列表")
        data = load_store()
        have = {g.get("term") for g in data.get("term_guards", [])}
        new_items, skipped = [], 0
        for g in incoming:
            term = g.get("term")
            if not term:
                continue
            if term in have:
                skipped += 1
                continue
            data["term_guards"].append(g)
            have.add(term)
            new_items.append(term)
        if args.dry_run:
            print("dry-run：将导入 %d 条新守卫，跳过 %d 条已存在"
                  % (len(new_items), skipped))
            return
        if new_items:
            save_store(data)
        print("导入完成：新增 %d 条、跳过 %d 条已存在（现库共 %d 条）"
              % (len(new_items), skipped, len(data["term_guards"])))
        return


if __name__ == "__main__":
    hxt_core.cli_entry(main)
