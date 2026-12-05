#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
境界体系扫描器 —— 从分章文本中反推修为体系，产出候选表供人工/模型确认。

为什么需要它：
    境界体系是「全局」概念，不能由逐批抽取各自建立。
    10 章一批的抽取视角看不到全貌，各批次独立编号 order 必然冲突，
    结果是「筑基」被排成 order=1，练气丢失，power_history 全空。

    正确流程：chunk 之后、分批抽取之前就全文扫描 → ``write`` 直接写出可用的
             realms.json → 抽取时每批都按同一套 id 填 power_history
             → merge.py 以此为权威，批次内联的 realms 只作补充。
             这样只需要 merge 一次；先抽后建会让各批各自编号，再改就得重跑。

用法：
    python scripts/realms.py --book output/example-book                # 扫描并打印报告（scan）
    python scripts/realms.py --book output/example-book write          # 写出 realms.json + 候选统计
    python scripts/realms.py --book output/example-book check realms.json  # 校验数据是否符合体系
"""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _bootstrap  # noqa: E402,F401  (支持扁平模块分发形态)
from novel_atlas.book import add_book, add_json, book_of, emit_json  # noqa: E402

# 通用境界词表（按从低到高的常见序列，仅作候选提示，不预设某本书的顺序）
REALM_WORDS = [
    "炼气", "练气", "引气", "聚气", "凝气",
    "筑基", "开光", "融合", "心动", "灵寂",
    "结丹", "金丹", "元婴", "化神", "炼虚",
    "合体", "大乘", "渡劫", "仙人", "真仙",
    "斗者", "斗师", "大斗师", "斗灵", "斗王", "斗皇", "斗宗", "斗尊", "斗圣", "斗帝",
    "武徒", "武者", "武师", "大武师", "武灵", "武宗", "武尊", "武皇", "武圣", "武帝",
    "凝元", "开元", "通灵", "通神", "先天", "后天",
]

# 层级表述：第一层 / 第三重 / 第五品 / 第七阶
LAYER_RE = re.compile(r"第\s*([一二三四五六七八九十百零〇\d]+)\s*([层重品阶段])")
# 功法名候选：以 功/诀/经/法/术/典/篇 结尾的 2-5 字词
TECH_NAME_RE = re.compile(r"[\u4e00-\u9fa5]{2,4}(?:功|诀|经|法|术|典|篇)")
# 虚词前缀，出现在功法名前说明是误切
STOP_PREFIX = ("这是", "那是", "你能", "我能", "他把", "她把", "并", "但", "则", "而",
               "的", "了", "在", "把", "将", "被", "从", "向", "对", "与", "和")

CN_NUM = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9, "十": 10, "百": 100}

# 常见误词：出现频繁但多半不是境界（"后天加染""怦然心动""融合到一起"）。
# 默认降权，命中句一并打印，由执行 agent 决定是否真正建条目。
NOISE_WORDS = {"后天", "心动", "融合", "通灵", "练气打坐", "先天"}
NOISE_WEIGHT = 0.2
# 「引气入体」「引气入丹田」是动作，不是境界名。只在后面不接这些宾语时计数，
# 这样「引气期」「引气三层」仍会被当成境界词收进来。
PHRASE_NOISE_RE = {
    "引气": re.compile(r"引气(?!入体|入气|入脉|入丹田)"),
}
QUOTE_RE = re.compile(r"ch\d+(?::p\d+)?")

# 同一境界的两种写法。全书同时出现时**必须**只留一条：否则「炼气 / 练气」
# 会被排成相邻两级，战力表凭空多出一档。只收几乎必然同义的几组，其余
# （引气 / 聚气 / 凝气、开光 / 融合 ……）可能是不同书的独立叫法，不合并。
SYNONYM_GROUPS = (("炼气", "练气"), ("结丹", "金丹"))


def cn2int(s):
    """中文数字转整数，支持 1-99 与百位。失败返回 None。"""
    s = s.strip()
    if not s:
        return None
    if s.isdigit():
        return int(s)
    if s == "十":
        return 10
    total, section, last = 0, 0, 0
    for ch in s:
        if ch in CN_NUM:
            v = CN_NUM[ch]
            if v == 100:
                section = (section or 1) * 100
                total += section
                section = 0
            elif v == 10:
                section = (section or 1) * 10
            else:
                section += v
                last = v
        else:
            return None
    return total + section


def load_chapters(root):
    ch_dir = Path(root) / "chapters"
    if not ch_dir.exists():
        raise SystemExit(f"找不到 {ch_dir}，请先运行 chunk.py")
    out = []
    for p in sorted(ch_dir.glob("ch-*.txt")):
        m = re.search(r"ch-(\d+)", p.name)
        if not m:
            continue
        out.append((int(m.group(1)), p.read_text(encoding="utf-8", errors="replace")))
    return out


def scan(chapters):
    """返回 {realm_word: {count, first_ch, chapters:set}} 与功法层级候选。"""
    words = defaultdict(lambda: {"count": 0, "weight": 0.0, "first_ch": None,
                                 "chapters": set(), "sample": ""})
    layers = defaultdict(lambda: {"count": 0, "first_ch": None, "chapters": set(), "max": 0})
    techs = defaultdict(lambda: {"count": 0, "first_ch": None, "max_layer": 0, "chapters": set()})

    # 第一遍：全书功法名候选（按出现频次，用于第二遍就近匹配）
    name_freq = Counter()
    for _, text in chapters:
        for m in TECH_NAME_RE.finditer(text):
            n = m.group(0)
            if not any(n.startswith(p) for p in STOP_PREFIX):
                name_freq[n] += 1
    known_techs = {n for n, c in name_freq.items() if c >= 3}

    for ch, text in chapters:
        for w in REALM_WORDS:
            c = (len(PHRASE_NOISE_RE[w].findall(text))
                 if w in PHRASE_NOISE_RE else text.count(w))
            if c:
                r = words[w]
                r["count"] += c
                r["weight"] += c * (NOISE_WEIGHT if w in NOISE_WORDS else 1.0)
                r["chapters"].add(ch)
                if r["first_ch"] is None:
                    r["first_ch"] = ch
                    i = text.find(w)
                    r["sample"] = re.sub(r"\s+", " ", text[max(0, i - 12):i + len(w) + 12])

        for m in LAYER_RE.finditer(text):
            n = cn2int(m.group(1))
            if not n:
                continue
            key = m.group(2)
            r = layers[key]
            r["count"] += 1
            r["chapters"].add(ch)
            r["max"] = max(r["max"], n)
            if r["first_ch"] is None:
                r["first_ch"] = ch

            # 层数左侧 14 字内找最近的已知功法名
            left = text[max(0, m.start() - 14):m.start()]
            hit = None
            for name in known_techs:
                if name in left and (hit is None or left.rfind(name) > left.rfind(hit)):
                    hit = name
            t = techs[hit or "(未标注功法)"]
            t["count"] += 1
            t["chapters"].add(ch)
            t["max_layer"] = max(t["max_layer"], n)
            if t["first_ch"] is None:
                t["first_ch"] = ch

    return words, layers, techs


def compose_realms(words):
    """扫描结果 → 结构合法的 ``realms[]``（order 从 1 连续递增，id 带 ``r_``）。

    排序依据是 :data:`REALM_WORDS` 的**表内次序**，不是首现章：多数书的境界词
    第 1 章就全出现了（「传说中化神期的老怪」），按首现排会把化神排到第一位，
    正是 schema 里记的那个坑（把筑基排成 order=1）。

    刻意留空的三处，避免给出看似权威的错误：
    ``stages``（不同书的分层方式不同，见 candidate 的 ``layer_max``）、
    ``desc``（全书视角说明得读原文写）、``power_history``（要回原文核）。

    同义写法只留权重最高的一条，其余并进来（``first_ch`` 取更早的那个）。
    """
    if not words:
        return []
    idx = {w: i for i, w in enumerate(REALM_WORDS)}
    alias_of = {}
    for group in SYNONYM_GROUPS:
        hit = [w for w in group if w in words]
        if len(hit) > 1:
            keep = max(hit, key=lambda w: (words[w]["weight"], -idx[w]))
            for w in hit:
                if w != keep:
                    alias_of[w] = keep

    kept = sorted((w for w in words if w not in alias_of), key=lambda w: idx[w])
    realms = []
    for n, w in enumerate(kept, 1):
        first = words[w]["first_ch"]
        for a, k in alias_of.items():
            if k == w:
                first = min(first, words[a]["first_ch"])
        realms.append({"id": f"r_{n:02d}", "name": w, "order": n,
                       "stages": [], "first_ch": first})
    return realms


def report(words, layers, techs, chapters):
    print(f"扫描 {len(chapters)} 章，共 {sum(len(t) for _, t in chapters):,} 字\n")

    if words:
        print("=== 境界词（按首次出现章排序；噪声词已降权）===")
        print(f"  {'境界':<6} {'次数':>5} {'权重':>6}  {'首现':>5}  {'覆盖章数':>6}  命中句")
        for w, r in sorted(words.items(), key=lambda x: (x[1]["first_ch"], -x[1]["weight"])):
            flag = " ⚠噪声" if w in NOISE_WORDS else ""
            print(f"  {w:<6} {r['count']:>5} {r['weight']:>6.1f}  {r['first_ch']:>5}  "
                  f"{len(r['chapters']):>6}  {r['sample'][:40]}{flag}")
    else:
        print("=== 境界词 ===\n  未命中任何常见境界词")

    print()
    if layers:
        print("=== 层级表述（第X层/重/品）===")
        for k, r in sorted(layers.items(), key=lambda x: -x[1]["count"]):
            print(f"  「{k}」 出现 {r['count']} 次，最大层数 {r['max']}，首现 ch{r['first_ch']}")
    else:
        print("=== 层级表述 ===\n  未命中")

    print()
    if techs:
        print("=== 功法层级（功法名 + 第X层）===")
        for k, r in sorted(techs.items(), key=lambda x: -x[1]["count"])[:15]:
            print(f"  {k:<10} 出现 {r['count']:>4} 次，最高第 {r['max_layer']} 层，首现 ch{r['first_ch']}")
    else:
        print("=== 功法层级 ===\n  未命中")

    print("\n--- 提示 ---")
    if not words and not layers:
        print("境界词与层级表述都没命中：这本书可能没有境界体系（都市/悬疑/短篇常见）。")
        print("此时不必生成 realms.json，直接分批抽取 + merge 一次即可；不要为凑结构硬造境界。")
    elif layers and not words:
        print("本书用「第X层」表述修为，未出现标准境界词。")
        print("推论：层级序列本身就是境界骨架，realm.order 应按层数排。")
    elif words and layers:
        print("同时出现境界词与层级词，可能是「境界 + 小阶段」结构：")
        print("  realms[].stages 装层数，realm.order 装境界高低。")


def check(root, spec_path, as_json: bool = False):
    """校验体系文件；有 data.json 时再校验 power_history。"""
    spec_path = Path(spec_path)
    if not spec_path.is_file():
        # 没命中境界词的书本来就不写 realms.json（都市/悬疑/短篇常见）。
        # 照文档执行 check 不能甩一个 FileNotFoundError 给新用户。
        msg = (f"找不到体系文件：{spec_path}\n"
               "  这本书可能没有境界体系（都市 / 悬疑 / 短篇常见）；"
               "先跑 realms.py --book <书目录> write。\n"
               "  没命中境界词时 write 不生成 realms.json，也就不需要 check。")
        if as_json:
            emit_json("realms check", root, 1, spec=str(spec_path),
                      realms=0, checked_data=False, errors=[msg], warnings=[])
            return 1
        raise SystemExit(msg)
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    errs, warns = [], []
    realm_list = spec.get("realms") or []
    orders = [r.get("order") for r in realm_list]
    if orders != list(range(1, len(realm_list) + 1)):
        errs.append(f"realms[].order 必须从 1 连续递增：{orders}")
    ids = [r.get("id") for r in realm_list]
    if len(ids) != len(set(ids)):
        errs.append("realms[].id 有重复")
    for r in realm_list:
        stages = r.get("stages") or []
        if len(stages) != len(set(stages)):
            errs.append(f"{r.get('name')} 的 stages 有重复")
        for key in ("quote", "evidence", "first_quote"):
            val = r.get(key)
            if isinstance(val, str) and not QUOTE_RE.search(val):
                errs.append(f"{r.get('name')} 的 {key} 格式应为 chN:pM：{val}")

    data_path = Path(root) / "data.json"
    if not data_path.exists():
        code = 0 if not errs else 1
        if as_json:
            emit_json("realms check", root, code, spec=str(spec_path),
                      realms=len(realm_list), checked_data=False,
                      errors=errs, warnings=[])
            return code
        print(f"校验体系 {spec_path}: {len(realm_list)} 个境界")
        print("\n".join(errs) if errs else "无错误（未找到 data.json，只校验体系文件）")
        return code

    order = {r["id"]: r.get("order", 99) for r in realm_list}
    stages = {r["id"]: set(r.get("stages") or []) for r in realm_list}

    data = json.loads(data_path.read_text(encoding="utf-8"))

    for e in data["entities"]:
        ph = e.get("power_history") or []
        for i, p in enumerate(ph):
            if p.get("realm") not in order:
                errs.append(f"{e['name']}: 境界 {p.get('realm')} 不在体系中")
            elif p.get("stage") and stages[p["realm"]] and p["stage"] not in stages[p["realm"]]:
                errs.append(f"{e['name']}: 小阶段 {p['stage']} 不属于 {p['realm']}")
            if i and p["ch"] <= ph[i - 1]["ch"]:
                errs.append(f"{e['name']}: ch{p['ch']} 章号未递增")
            if i and order.get(p["realm"], 99) < order.get(ph[i - 1]["realm"], 99):
                warns.append(f"{e['name']}: ch{p['ch']} 由 {ph[i-1]['realm']} 降到 {p['realm']}（跌境？）")

    code = 0 if not errs else 1
    if as_json:
        emit_json("realms check", root, code, spec=str(spec_path),
                  realms=len(realm_list), checked_data=True,
                  entities=len(data["entities"]),
                  errors=errs, warnings=warns)
        return code
    print(f"校验 {len(data['entities'])} 个实体")
    print("\n".join(errs) if errs else "无错误")
    if warns:
        print("\n降境警告：")
        print("\n".join(warns))
    return code


def build_parser() -> argparse.ArgumentParser:
    """只建 parser，不解析参数；供 MCP / JSON Schema 反射使用。"""
    ap = argparse.ArgumentParser(
        description="扫描境界体系：产出候选 / 校验体系文件",
        epilog="不带子命令时等同 scan（只打印，不写文件）。")
    add_book(ap)
    sub = ap.add_subparsers(dest="mode", metavar="{scan,write,check}")

    sub.add_parser("scan", help="只扫描并打印境界词与图层上限（默认，不写文件）")
    p_write = sub.add_parser(
        "write", help="扫描并写出 realms.json（顺序已排好，可直接用）+ 候选统计")
    p_write.add_argument("--force", action="store_true",
                         help="realms.json 已存在时按扫描结果重建（会覆盖手写的）")
    p_check = sub.add_parser("check", help="校验 realms.json 的结构、order 与 power_history")
    p_check.add_argument("spec", nargs="?", default="",
                         help="体系文件路径（相对书目录或绝对路径）")
    add_json(ap)
    for _p in sub.choices.values():
        add_json(_p, hidden=True)
    return ap


def main():
    ap = build_parser()
    args = ap.parse_args()
    if not args.mode:
        args.mode = "scan"

    book = book_of(args.book)
    if args.mode == "check":
        if not args.spec:
            raise SystemExit("check 需要体系文件：realms.py --book <书目录> check realms.json")
        spec = Path(args.spec)
        # 相对路径先在书目录里找，再退回当前目录——realm 体系本来就放在书目录下。
        # 两边都没有时也指向书目录，让「找不到」的提示给出可操作的路径。
        if not spec.is_absolute() and not spec.is_file():
            spec = book / spec
        raise SystemExit(check(book, spec, as_json=args.json))

    chapters = load_chapters(book)
    words, layers, techs = scan(chapters)

    out = None
    cand = None
    realms, spec_out, spec_state = [], None, ""
    if args.mode == "write":
        # 候选统计：给「体系长什么样」留证，order 排错时是回查依据
        cand = {
            "note": ("扫描统计，供核对；realms.json 已按 REALM_WORDS 的序列自动排好，"
                     "两者不一致时以 realms.json 为准"),
            "realm_words": [
                {"name": w, "count": r["count"], "weight": round(r["weight"], 1),
                 "first_ch": r["first_ch"], "sample": r["sample"]}
                for w, r in sorted(words.items(), key=lambda x: -(x[1]["weight"]))
            ],
            "layer_max": {k: v["max"] for k, v in layers.items()},
            "techniques": [
                {"name": k, "max_layer": v["max_layer"], "first_ch": v["first_ch"]}
                for k, v in sorted(techs.items(), key=lambda x: -x[1]["count"])[:30]
            ],
        }
        out = Path(book) / "realms.candidate.json"
        out.write_text(json.dumps(cand, ensure_ascii=False, indent=2), encoding="utf-8")

        # 体系本体：结构已合法（order 从 1 连续、id 带 r_ 前缀），merge 可直接读
        realms = compose_realms(words)
        spec_path = Path(book) / "realms.json"
        if not realms:
            spec_state = "empty"
        elif spec_path.exists() and not args.force:
            spec_state = "exists"      # 人工改过的不能被扫描结果盖掉
        else:
            spec_path.write_text(
                json.dumps({"realms": realms, "power_history": {}},
                           ensure_ascii=False, indent=2), encoding="utf-8")
            spec_out, spec_state = spec_path, "written"

    if args.json:
        emit_json(f"realms {args.mode}", book, 0,
                  chapters=len(chapters),
                  realms=realms,
                  realms_file=str(spec_out) if spec_out else None,
                  realms_state=spec_state or None,
                  realm_words=(cand or {}).get("realm_words") or [
                      {"name": w, "count": r["count"], "weight": round(r["weight"], 1),
                       "first_ch": r["first_ch"]}
                      for w, r in sorted(words.items(), key=lambda x: -(x[1]["weight"]))],
                  layer_max={k: v["max"] for k, v in layers.items()},
                  techniques=(cand or {}).get("techniques") or [
                      {"name": k, "max_layer": v["max_layer"], "first_ch": v["first_ch"]}
                      for k, v in sorted(techs.items(), key=lambda x: -x[1]["count"])[:30]],
                  candidate_file=str(out) if out else None)
        return 0

    report(words, layers, techs, chapters)
    if out:
        print(f"\n扫描统计  {out}")
    if spec_state == "written":
        print(f"境界体系  {spec_out}（{len(realms)} 级，order 1–{len(realms)}）")
        for r in realms:
            print(f"  {r['order']}. {r['name']:<4} 首现 ch{r['first_ch']}  id {r['id']}")
        print("  下一步：分批抽取直接用上面的 id 作 power_history.realm，"
              "之后跑一次 merge.py（不需要再扫一遍）")
        if layers and not any(r["stages"] for r in realms):
            print(f"  stages 留空。要分层就按 candidate 的 layer_max "
                  f"（{', '.join(f'{k}最多{v}' for k, v in layers.items())}）补 realms[].stages")
    elif spec_state == "exists":
        print(f"\n境界体系  {book / 'realms.json'} 已存在，未覆盖"
              "（要按本次扫描重建加 --force）")
    elif spec_state == "empty":
        print("\n境界体系  未生成 realms.json（本次扫描没命中境界词或层级表述）")


if __name__ == "__main__":
    main()
