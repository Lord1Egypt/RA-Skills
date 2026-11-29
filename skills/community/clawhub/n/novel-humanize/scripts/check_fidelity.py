#!/usr/bin/env python3
"""保真校验：对比原稿与改稿，检查人名/专名/数字/书名号内容是否丢失或新增，字数偏差与对白行数是否异常。

用法:
    python3 check_fidelity.py 原稿.txt 改稿.txt [--names "林晚,老周,张总"] [--names-file 人物表.txt] [--max-drift 0.2] [--json]

退出码: 0 通过；1 有硬性差异（专名/数字/书名丢失或新增，或字数偏差超限）；2 输入错误。
自动提取的人名是推测值，有「人物表」时务必用 --names-file 传入。
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import style_profile as sp  # noqa: E402

NUM = re.compile(r"\d+(?:\.\d+)?(?:%|万|亿|元|块|年|月|日|号|点|岁|斤|米|公里|公里)?")
BOOK = re.compile(r"《([^》]{1,30})》")
BRACKET = re.compile(r"「([^」]{1,30})」")
NAME_HINT = re.compile(r"([\u4e00-\u9fa5]{2,3})(?:说道|说|道|问道|问|喊|笑|叹|答|看了一眼|点了点|摇了摇|把|被|没|站在|坐下|拿起|递|接过|转身|抬头|低头|低下头|低声|先看见|从)")
NAME_START = re.compile(r"(?:^|\n|[。！？”])\s*([\u4e00-\u9fa5]{2,3})(?=把|没|站|坐|走|来|去|看|听|拿|递|接|点|摇|笑|叹|低|抬|转|回|想)", re.M)
KIN = re.compile(r"((?:老|小|大)[\u4e00-\u9fa5](?![太师板家娘爷奶哥姐弟妹叔婶])|[\u4e00-\u9fa5](?:姐|哥|叔|婶|伯|爷|奶|总|老师|医生|警官))")
STOP_NAMES = set("""他说 她说 它说 他们 她们 我们 你们 自己 对方 两人 一人 有人 旁人 众人 人家 别人 大家 这个 那个 东西 时候 知道 觉得 看着 说着 笑着 叹了 其实 而且 但是 可是 然后 不过 只是 已经 还是 所以 因为 母亲 父亲 哥哥 姐姐 弟弟 妹妹 奶奶 爷爷 叔叔 阿姨 老板 老师 医生 司机 邻居 孩子 老人 老太 女孩 男孩 进屋 出门 进门 回屋 上楼 下楼 进来 出去 回来 过来""".split())


PRONOUN_START = re.compile(r"^[他她它我你这那谁哪们]")
STRIP_TAIL = "的了着过是在和与就都也还不没我你他她它说道问喊笑叹答看把被站坐拿递接转抬低先从"


def auto_names(text):
    """推测人名：动词提示 + 段首 + 亲属称谓，合并去重后按真实出现次数（≥2）过滤。"""
    cands = {m.group(1) for m in NAME_HINT.finditer(text)}
    cands |= {m.group(1) for m in NAME_START.finditer(text)}
    cands |= {m.group(1) for m in KIN.finditer(text)}
    out = set()
    for tok in cands:
        if tok[-1] in STRIP_TAIL:
            tok = tok[:-1]
        if any(ch in tok[:-1] for ch in "说道问喊笑叹答"):
            continue
        if len(tok) >= 2 and tok not in STOP_NAMES and not PRONOUN_START.match(tok) \
                and len(re.findall(re.escape(tok), text)) >= 2:
            out.add(tok)
    return out


def count_occurrences(items, text):
    return {i: len(re.findall(re.escape(i), text)) for i in items}


def check(original, revised, names=None, max_drift=0.2):
    auto = auto_names(original)
    specified = names is not None
    names = set(names) if names else auto
    names = {n for n in names if n in original}  # 人物表里没出场的不比

    nums_o, nums_r = set(NUM.findall(original)), set(NUM.findall(revised))
    books_o, books_r = set(BOOK.findall(original)), set(BOOK.findall(revised))
    brs_o, brs_r = set(BRACKET.findall(original)), set(BRACKET.findall(revised))
    occ_o, occ_r = count_occurrences(names, original), count_occurrences(names, revised)
    new_names = auto_names(revised) - auto - set(names)

    drift = (len(revised) - len(original)) / max(1, len(original))
    dlg_o = sum(1 for p in sp.split_paragraphs(original) if sp.QUOTE_START.match(p))
    dlg_r = sum(1 for p in sp.split_paragraphs(revised) if sp.QUOTE_START.match(p))

    hard = {
        "人名丢失": sorted(n for n in names if occ_r[n] == 0),
        "人名出现次数骤减": sorted("%s(%d→%d)" % (n, occ_o[n], occ_r[n]) for n in names if occ_o[n] >= 3 and occ_r[n] * 3 <= occ_o[n]),
        "数字丢失": sorted(nums_o - nums_r),
        "数字新增": sorted(nums_r - nums_o),
        "书名号内容变化": sorted(sym for sym in books_o ^ books_r),
        "「」内容变化": sorted(sym for sym in brs_o ^ brs_r),
        "字数偏差超限": ["%.0f%%（限 ±%.0f%%）" % (drift * 100, max_drift * 100)] if abs(drift) > max_drift else [],
    }
    soft = {
        "疑似新增人名": sorted(new_names),
        "对白行数变化": ["%d→%d" % (dlg_o, dlg_r)] if dlg_o != dlg_r else [],
    }
    return {
        "names_checked": sorted(names),
        "names_source": "指定" if specified else "自动推测",
        "char_count": {"original": len(original), "revised": len(revised), "drift": round(drift, 3)},
        "dialogue_paragraphs": {"original": dlg_o, "revised": dlg_r},
        "hard_failures": {k: v for k, v in hard.items() if v},
        "soft_warnings": {k: v for k, v in soft.items() if v},
        "passed": not any(hard.values()),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="改稿保真校验")
    ap.add_argument("original")
    ap.add_argument("revised")
    ap.add_argument("--names", help="逗号分隔的人名/专名")
    ap.add_argument("--names-file", help="每行一个名字的文本文件（人物表）")
    ap.add_argument("--max-drift", type=float, default=0.2, help="允许的字数偏差比例（默认 0.2）")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        original = Path(a.original).read_text(encoding="utf-8")
        revised = Path(a.revised).read_text(encoding="utf-8")
    except OSError as e:
        print("读取失败：%s" % e, file=sys.stderr)
        return 2
    names = None
    if a.names_file:
        names = {l.strip() for l in Path(a.names_file).read_text(encoding="utf-8").splitlines() if l.strip()}
    if a.names:
        names = (names or set()) | {n.strip() for n in a.names.split(",") if n.strip()}
    rep = check(original, revised, names, a.max_drift)
    if a.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print("保真校验：%s ｜ 人名 %d 个（%s）｜ 字数 %d→%d（%+.0f%%）｜ 对白段 %d→%d" % (
            "通过" if rep["passed"] else "未通过", len(rep["names_checked"]), rep["names_source"],
            rep["char_count"]["original"], rep["char_count"]["revised"], rep["char_count"]["drift"] * 100,
            rep["dialogue_paragraphs"]["original"], rep["dialogue_paragraphs"]["revised"]))
        for k, v in rep["hard_failures"].items():
            print("  ✗ %s：%s" % (k, "、".join(v)))
        for k, v in rep["soft_warnings"].items():
            print("  ! %s：%s" % (k, "、".join(v)))
    return 0 if rep["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
