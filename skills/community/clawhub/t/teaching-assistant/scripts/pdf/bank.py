# -*- coding: utf-8 -*-
"""步骤 6：抓全量题库（题干 + 选项 + 正确答案 + 解析 + 难度）→ questions_bank.json

为什么教师端 view-work 页就够：该页 `answerDiv` 里自带"答案：A / 难度：0.8(易) / 答案解析"，
所以组卷用的是**真实题+真实答案**，不需要 AI 编题，也不需要人工审答案。

用法：
  python bank.py <课程> <班级>            # 抓取并写 out/<班级>/questions_bank.json
  python bank.py <课程> <班级> --stats     # 只打印统计
输出字段：
  id        作业名-题号
  work      作业名            module  作业对应的知识模块（来自 modules.json）
  type      单选/填空/判断/简答/多选
  stem      题干（去标签、去图片）
  options   [{k:'A', text:'…'}]（仅选择题）
  answer    正确答案（判断为 对/错；填空为原答案文本）
  difficulty 0~1（越大越难，页面给的是"0.8 (易)"这种）
  analysis  答案解析（没写就空）
  objective 是否可自动判分（单选/判断/填空=yes，简答=no）
"""
import html as htmllib
import os
import re
import sys

from common import dump, load, pick_last_work

LIST_URL = "https://mooc2-ans.chaoxing.com/mooc2-ans/work/list"
VIEW_URL = "https://mooc2-ans.chaoxing.com/mooc2-ans/work/library/view-work"

_TYPE_RULES = [("多选", "多选"), ("单选", "单选"), ("填空", "填空"),
               ("判断", "判断"), ("简答", "简答"), ("论述", "简答")]


def _clean(s):
    s = re.sub(r"<img[^>]*>", "", s or "")
    s = re.sub(r"<[^>]+>", " ", s)
    s = htmllib.unescape(s).replace("\xa0", " ").replace("\u3000", " ")
    return re.sub(r"\s+", " ", s).strip()


def _block_type(block_html):
    """题型取该题所在区块的题型标题，取不到就用题号/选项推断。"""
    return None


def parse_page(body, work, module):
    """把一页作业详情切成题块并解析。

    切分依据是 stem_con 出现位置（不是 typeDiv：不同题型的容器 class 带空格变体，容易漏切）。
    """
    marks = []
    for m in re.finditer(r'<h2 class="title">([^<]+)</h2>', body):
        t = _clean(m.group(1))
        typ = next((v for k, v in _TYPE_RULES if k in t), "其他")
        marks.append((m.start(), typ))
    starts = [m.start() for m in re.finditer(r'class="stem_con', body)]
    out = []
    for i, start in enumerate(starts):
        seg = body[start:(starts[i + 1] if i + 1 < len(starts) else len(body))]
        typ = next((t for pos, t in reversed(marks) if pos < start), "其他")

        m = re.search(r'class="stem_con[^"]*">(.*?)</div>', seg, re.S)
        stem = _clean(m.group(1)) if m else ""
        stem = re.sub(r"^\d+[.、]\s*", "", stem).strip()
        if not stem:
            continue

        opts = [{"k": _clean(k), "text": _clean(v)} for k, v in
                re.findall(r'class="num_option fl">([A-F])[.、]?</span>\s*<div class="fl answer_p">(.*?)</div>',
                           seg, re.S)]

        ma = re.search(r'class="answer_tit">\s*答案[:：]\s*(?:<p>(.*?)</p>|(.*?))</div>', seg, re.S)
        ans = _clean((ma.group(1) or ma.group(2)) if ma else "")
        # 填空题的答案不在 answer_tit，而在 tiankong_con 的 p_wid1000 里（多个空用 | 分隔）
        if not ans:
            tk = re.findall(r'class="p_wid1000 fl">\s*(?:<p>(.*?)</p>|(.*?))</div>', seg, re.S)
            parts = [_clean(a or c) for a, c in tk]
            ans = " | ".join(p for p in parts if p)
        # 难度：页面给 "0.8 (易)"，0.8 表示容易；转成 1-0.8=0.2 难度值更有用，但直接保留原值 + label
        md = re.search(r'难度：\s*</span>\s*<div class="answer1050 fl colorShallow">\s*([\d.]+)', seg)
        diff_raw = float(md.group(1)) if md else None
        diff_label = None
        if md:
            ml = re.search(r'难度：\s*</span>\s*<div class="answer1050 fl colorShallow">\s*[\d.]+\s*\(([^)]+)\)', seg)
            diff_label = ml.group(1) if ml else None
        man = re.search(r'答案解析：\s*</span>\s*<div class="answer1050 fl colorShallow">(.*?)</div>', seg, re.S)
        analysis = _clean(man.group(1)) if man else ""

        if typ == "其他":
            typ = "单选" if len(opts) >= 2 else ("判断" if ans in ("对", "错", "正确", "错误", "√", "×") else "填空")
        objective = typ in ("单选", "多选", "判断", "填空")
        # 判断题统一成 对/错
        if typ == "判断":
            ans = "对" if ans in ("对", "正确", "√", "T", "true", "True") else "错"
        out.append({"work": work, "module": module, "type": typ, "stem": stem,
                    "options": opts, "answer": ans,
                    "difficulty": diff_raw, "difficultyLabel": diff_label,
                    "analysis": analysis, "objective": objective})
    for i, q in enumerate(out, 1):
        q["id"] = "%s-%02d" % (work, i)
    return out


def run(course, clazz, outdir, **kw):
    from chaoxing import match_clazz
    from schedule import load_session

    cx = load_session()
    if cx is None:
        raise SystemExit("SESSION_EXPIRED: 先运行 python scripts/run_report.py --qr 扫码登录")
    hit = [c for c in cx.get_courses() if c["name"] == course]
    if not hit:
        raise SystemExit("课程不存在：" + course)
    tok = cx.enter_course(hit[0]["courseId"], hit[0]["enc"], hit[0]["personId"])
    cid = match_clazz(cx.get_all_clazzes(tok), clazz)["clazzid"]

    D = load(os.path.join(outdir, "fulldata.json")) or {}
    M = load(os.path.join(outdir, "modules.json")) or {}
    mods = M.get("modules") or {}

    page = cx.s.get(LIST_URL, params={"courseid": tok["courseid"], "clazzid": cid,
                                      "cpi": tok.get("cpi", ""), "ut": "t"}, timeout=20).text
    qs, works = [], []
    for w in D.get("works") or []:
        nm = w["workName"]
        m = re.search(r"viewWork\('([0-9a-f]{32})','(\d+)','(\d+)'\);?\">" + re.escape(nm) + r"</h2>", page)
        if not m:
            print("  [skip] %s 列表页无 uuid" % nm)
            continue
        uuid, wid, _ = m.groups()
        body = cx.s.get(VIEW_URL, params={"courseid": tok["courseid"], "clazzid": cid,
                                         "workId": uuid, "cpi": tok.get("cpi", ""),
                                         "id": wid, "from": ""}, timeout=25).text
        got = parse_page(body, nm, mods.get(nm, ""))
        no_ans = [q["id"] for q in got if not q["answer"]]
        qs.extend(got)
        works.append({"name": nm, "module": mods.get(nm, ""), "count": len(got),
                      "noAnswer": len(no_ans)})
        print("  %-10s %-28s %2d 题  无答案 %d" % (nm, mods.get(nm, "?"), len(got), len(no_ans)))

    import datetime as _dt
    bank = {"course": course, "clazz": clazz, "works": works, "questions": qs,
            "fetch_time": _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "stats": {"total": len(qs),
                      "objective": sum(1 for q in qs if q["objective"]),
                      "with_analysis": sum(1 for q in qs if q["analysis"]),
                      "no_answer": sum(1 for q in qs if not q["answer"])}}
    p = dump(bank, os.path.join(outdir, "questions_bank.json"))
    print("[bank] %d 题（可判分 %d，有解析 %d，缺答案 %d）"
          % (bank["stats"]["total"], bank["stats"]["objective"],
             bank["stats"]["with_analysis"], bank["stats"]["no_answer"]))
    print("  → " + p)
    return bank


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 1
    course, clazz = argv[1], argv[2]
    from common import class_dir
    outdir = class_dir(clazz, course=course)
    if "--stats" in argv:
        b = load(os.path.join(outdir, "questions_bank.json")) or {}
        print(b.get("stats"))
        for w in b.get("works") or []:
            print("  %-10s %-28s %d 题" % (w["name"], w["module"], w["count"]))
        return 0
    run(course, clazz, outdir)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
