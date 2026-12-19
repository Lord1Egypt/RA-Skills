# -*- coding: utf-8 -*-
"""步骤 2：抓取每次作业的真实题干 → questions.json（知识点必须来自真题，不能只用"作业3"编号）。

关键：作业列表页 HTML 里 `viewWork('<32位uuid>','<workId>','<clazzid>')`
的 uuid 才是作业详情的钥匙；真实接口是
  /mooc2-ans/work/library/view-work?courseid=&clazzid=&workId=<uuid>&cpi=&id=<workId>
（doHomework / workDetail 一律 404，别再试。）
"""
import html as htmllib
import os
import re

from common import dump, load, score_of

LIST_URL = "https://mooc2-ans.chaoxing.com/mooc2-ans/work/list"
VIEW_URL = "https://mooc2-ans.chaoxing.com/mooc2-ans/work/library/view-work"


def _clean(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = htmllib.unescape(s)
    s = s.replace("\xa0", " ").replace("\u3000", " ")
    return re.sub(r"\s+", " ", s).strip()


def _ctx(cx, course, clazz):
    from chaoxing import match_clazz
    courses = cx.get_courses()
    hit = [c for c in courses if c["name"] == course]
    if not hit:
        raise SystemExit(f"课程不存在：{course}。可用：" + "、".join(c["name"] for c in courses))
    tok = cx.enter_course(hit[0]["courseId"], hit[0]["enc"], hit[0]["personId"])
    cid = match_clazz(cx.get_all_clazzes(tok), clazz)["clazzid"]
    return tok, cid


def run(course, clazz, outdir, **kw):
    from schedule import load_session

    cx = load_session()
    if cx is None:
        raise SystemExit("SESSION_EXPIRED: 先运行 python scripts/run_report.py --qr 扫码登录")

    D = load(os.path.join(outdir, "fulldata.json"))
    if not D:
        raise SystemExit("缺少 fulldata.json，请先执行 data 步骤")
    tok, cid = _ctx(cx, course, clazz)

    r = cx.s.get(LIST_URL, params={"courseid": tok["courseid"], "clazzid": cid,
                                   "cpi": tok.get("cpi", ""), "ut": "t"}, timeout=20)
    page = r.text
    print("[questions] 作业列表页 %d 字节" % len(page))

    # 列表页每个作业可能出现两次（同名跨班共享），按作业名收集全部 (uuid, wid) 候选；
    # HTML 有两种形态：viewWork('..','..','..');">名字</h2> 与 viewWork('..','..','..')">\n名字</h2>
    cand = {}
    for uuid, wid, _c, nm in re.findall(
            r"viewWork\('([0-9a-f]{32})','(\d+)','(\d+)'\);?\">\s*([^<]+?)\s*</h2>", page):
        cand.setdefault(nm.strip(), []).append((uuid, wid))
    # 兼容旧形态（h2 与 viewWork 之间无换行）
    for uuid, wid, _c, nm in re.findall(
            r"viewWork\('([0-9a-f]{32})','(\d+)','(\d+)'\);?\">" + r"([^<]+?)</h2>", page):
        cand.setdefault(nm.strip(), []).append((uuid, wid))

    result = {}
    for w in D["works"]:
        nm = w["workName"]
        pairs = cand.get(nm, [])
        if not pairs:
            print("  [skip] %s 未在列表页找到 uuid" % nm)
            continue
        stems, types = [], []
        for uuid, wid in pairs:  # 依次尝试各候选，抓到题干为止
            rv = cx.s.get(VIEW_URL, params={"courseid": tok["courseid"], "clazzid": cid,
                                            "workId": uuid, "cpi": tok.get("cpi", ""),
                                            "id": wid, "from": ""}, timeout=20)
            body = rv.text
            types = [_clean(t) for t in re.findall(r'<h2 class="title">([^<]+)</h2>', body)]
            stems = [_clean(s) for s in re.findall(r'<div class="stem_con[^"]*">(.*?)</div>', body, re.S)]
            stems = [s for s in stems if s and len(s) > 3]
            if stems:
                break
        if not stems:
            print("  [skip] %s %d 个候选 wid 均未取到题干" % (nm, len(pairs)))
            continue
        result[nm] = {"types": types, "stems": stems,
                      "avgScore": w.get("avgScore"), "questionNum": w.get("questionNum")}
        print("  %-10s 均分 %-6s 题型 %s 题干 %d 条"
              % (nm, w.get("avgScore"), "/".join(types) or "-", len(stems)))
        for s in stems[:3]:
            print("     · " + s[:60])

    dump(result, os.path.join(outdir, "questions.json"))
    print("[questions] 已保存 questions.json（%d 次作业）" % len(result))
    if any(not v["stems"] for v in result.values()):
        print("[warn] 有作业未取到题干，知识点映射需人工补齐")
    return result
