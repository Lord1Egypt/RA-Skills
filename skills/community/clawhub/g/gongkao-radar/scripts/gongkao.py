# -*- coding: utf-8 -*-
"""考公资料 —— 两段式检索层。

不采集、不存库：采集与验链全部交给同目录的 radar.py（原样复用），
本文件只做四件事：抽槽位 → 回捞主体词 → 生成二跳查询词 → 合并重排成"备考路径"。

命令：
    plan    "<原话>"            抽五个槽位 + 粗查词
    harvest "<科目/原话>" --auto 单独跑回捞，看主体词长什么样
    run     "<原话>" --auto      一条龙：两跳 + 合并 + 路径
    run     "<原话>" --queries "q1|q2|q3"   用模型自己规划的查询词执行

零第三方依赖，Python 3.8+。
"""
import argparse
import collections
import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RADAR = os.path.join(HERE, "radar.py")
CY = datetime.date.today().year

try:  # Windows 控制台中文
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ---------------------------------------------------------------- 词表（无品牌）

SUBJECTS = [
    ("行测", ["行测", "行政职业能力", "职测"]),
    ("申论", ["申论"]),
    ("面试", ["面试", "结构化", "无领导"]),
    ("公基", ["公基", "公共基础"]),
    ("公安", ["公安", "招警"]),
]

MODULES = [
    ("资料分析", ["资料分析"]),
    ("判断推理", ["判断推理", "判断"]),
    ("言语理解", ["言语理解", "言语"]),
    ("数量关系", ["数量关系", "数量"]),
    ("常识判断", ["常识"]),
    ("归纳概括", ["归纳概括", "概括"]),
    ("综合分析", ["综合分析"]),
    ("贯彻执行", ["贯彻执行", "公文"]),
    ("大作文", ["大作文", "文章写作", "作文"]),
]

# 模块 → 科目：标题没写科目、但写了这些模块，科目就定死了
MODULE_SUBJECT = {
    "资料分析": "行测", "判断推理": "行测", "言语理解": "行测",
    "数量关系": "行测", "常识判断": "行测",
    "归纳概括": "申论", "综合分析": "申论", "贯彻执行": "申论", "大作文": "申论",
}

# 一眼就不是公考的东西：出现就剔，免得"演讲口才""中考"混进来
OFF_TOPIC = ("少儿", "少年", "口才", "演讲", "主持", "艺考", "中考", "高考", "小升初",
             "幼儿园", "考研", "四六级", "雅思", "托福", "法考", "注册会计师", "专八")

STAGE_RULES = [
    ("冲刺", ["冲刺", "考前", "押题", "最后一个月", "密卷"]),
    ("刷题", ["刷题", "做题", "练习", "正确率", "题库", "5000题", "真题", "历年", "试题"]),
    ("专项", ["专项", "提分", "薄弱", "差", "听不懂"]),
    ("基础", ["怎么准备", "怎么开始", "零基础", "入门", "没学过", "怎么复习", "备考"]),
]

FORM_RULES = [
    ("真题", ["真题", "历年", "试题"]),
    ("题库", ["题库", "刷题", "5000题", "1000题", "练习册"]),
    ("时政", ["时政", "热点", "半月谈"]),
    ("范文", ["范文", "申论文章"]),
    ("押题", ["押题", "密卷", "预测"]),
    ("文档", ["讲义", "笔记", "pdf", "电子版", "资料包"]),
    ("视频", ["系统课", "系统班", "全程班", "精讲", "网课", "视频", "课程"]),
]

# 抽主体词时的停用表：品类词、形式词、平台词、数量词都不算"谁在讲"
STOP = set("""
考公 公考 公务员 考试 国考 省考 事业编 事业单位 教师 编制
资料 合集 大全 全套 完整 完整版 最新 更新 整理 必备 精品 高清 无水印 提升 提前 通用 配套 赠送
视频 课程 网课 系统课 系统班 全程班 精讲 强化 基础 冲刺 专项 刷题 题库 真题
讲义 笔记 电子版 下载 分享 百度 夸克 网盘 链接 免费 版 全套 讲义
行测 申论 面试 公基 职测 公安 资料分析 判断推理 言语理解 数量关系 常识
分析 数量 判断 言语 常识 关系 理解 推理 概括 综合 公文 作文 应用文
归纳概括 综合分析 贯彻执行 大作文 公文 结构化 无领导
年 版 讲 集 季 第 全 套
已同步 同步 已更新 更新至 更新 完结 汇总 整理 打包 收藏 推荐 分享 新增 补充
修订 版本 无水印 高清 标清 中字 原版 转存 提取 秒传 长期 有效 失效 补链
""".split())

# 标题样板语：出现这些片段的一律不算"谁在讲"
JUNK = ("已同步", "同步", "更新", "整理", "汇总", "打包", "收藏", "推荐",
        "分享", "链接", "下载", "转存", "提取", "秒传", "有效", "失效",
        "补链", "新增", "补充", "修订", "无水印", "高清", "标清")

# 虚词与说明文用字：带这些字的片段一律不算"谁在讲"
FILLER = set("的了在是须请需如注我你他她它这那有和与及为把被从对就其之而且或可要会能已过还再也很更最都又个些每各位您们")

FORM_WORDS = {
    "视频": ["系统课", "精讲"],
    "真题": ["真题", "历年真题"],
    "题库": ["题库", "刷题"],
    "时政": ["时政", "热点"],
    "范文": ["范文"],
    "押题": ["押题", "密卷"],
    "文档": ["讲义", "笔记"],
}


# ---------------------------------------------------------------- 基础工具

def zh_only(s):
    return re.sub(r"[^\u4e00-\u9fa5]", " ", s)


def find_year(text):
    ys = [int(y) for y in re.findall(r"(20\d{2})", text)]
    ys = [y for y in ys if CY - 8 <= y <= CY + 2]
    return max(ys) if ys else 0


def first_hit(text, table):
    low = text.lower()
    for canon, words in table:
        for w in words:
            if w in low:
                return canon
    return ""


def extract_specs(title):
    """从标题抽规格。只抽标题里真写了的，抽不到就留空。"""
    t = title
    low = t.lower()
    subject = first_hit(t, SUBJECTS)
    module = first_hit(t, MODULES)
    # 模块本身就说明了科目，标题没写科目也能认出来（"言语理解刷题本"就是行测）
    if not subject and module:
        subject = MODULE_SUBJECT.get(module, "")
    year = find_year(t)

    form = ""
    for canon, words in FORM_RULES:
        if any(w in low for w in words):
            form = canon
            break

    lectures = 0
    m = re.search(r"(\d{1,3})\s*讲", t)
    if m:
        lectures = int(m.group(1))
    else:
        m = re.search(r"全\s*(\d{1,3})\s*[集讲课]", t)
        if m:
            lectures = int(m.group(1))
        else:
            m = re.search(r"第\s*(\d{1,3})\s*[-~至到]\s*(\d{1,3})\s*讲", t)
            if m:
                lectures = int(m.group(2))

    complete = ""
    if re.search(r"全集|完整|完结|全套|齐全|全\s*\d+\s*[集讲]", t):
        complete = "全集"
    elif re.search(r"缺|未完|更新至|已同步至|持续更新|试看|前\s*\d+\s*讲|仅前|部分", t):
        complete = "缺讲"

    return {
        "subject": subject,
        "module": module,
        "year": year,
        "form": form,
        "lectures": lectures,
        "complete": complete,
    }


def intent(text):
    """原话 → 五个槽位 + 粗查词（不含任何机构名）。"""
    subject = first_hit(text, SUBJECTS)
    module = first_hit(text, MODULES)
    stage = first_hit(text, STAGE_RULES) or "基础"
    form = first_hit(text, FORM_RULES)
    year = find_year(text)

    if not form:
        form = "真题" if stage == "刷题" else "视频"

    # 粗查词只用"形式词"，且绝不带年份——站点标题里很少写年份，带了就是 0 条
    fw_list = ["专项", "强化"] if stage == "专项" else (FORM_WORDS.get(form) or ["系统课"])
    fw = fw_list[0]
    q = f"{subject or '考公'} {fw}"
    queries = [q, f"{subject or '考公'} 真题"]

    return {
        "raw": text,
        "slots": {"subject": subject, "module": module, "stage": stage,
                  "form": form, "year": year},
        "queries": queries,
    }


# ---------------------------------------------------------------- 调度 radar

def call_radar(query, limit=20, verify=False):
    cmd = [sys.executable, RADAR, "search", query, "--limit", str(limit), "--json"]
    if not verify:
        cmd.append("--no-verify")
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=150)
    except subprocess.TimeoutExpired:
        return {"records": [], "total_found": 0, "error": "timeout", "query": query}
    out = (p.stdout or b"").decode("utf-8", "replace")
    i, j = out.find("{"), out.rfind("}")
    if i < 0 or j <= i:
        err = (p.stderr or b"").decode("utf-8", "replace")[:200]
        return {"records": [], "total_found": 0, "error": err or "no-json", "query": query}
    try:
        data = json.loads(out[i:j + 1])
    except Exception as e:
        return {"records": [], "total_found": 0, "error": str(e), "query": query}
    data["query"] = query
    return data


def total_of(d):
    """radar 的总数在三处出现过（total / meta.total_found / remaining+shown），取能拿到的最大值。"""
    v = d.get("total") or 0
    v = max(v, (d.get("meta") or {}).get("total_found") or 0)
    return max(v, len(d.get("records") or []))


def bracket_tokens(title):
    """方括号/括号里的东西最像"谁在讲"：版权方习惯把老师、机构、系列名放进去。"""
    out = []
    for m in re.finditer(r"[\[【（(]([^\]】）)]{2,16})[\]】）)]", title or ""):
        c = zh_only(m.group(1))
        for w in list(STOP):
            c = c.replace(w, " ")
        for seg in c.split():
            if 2 <= len(seg) <= 8 and seg not in STOP:
                out.append(seg)
    return out


def harvest(records, limit=6):
    """纯统计回捞主体词：不做品牌词典，谁出现得多谁浮上来。"""
    cnt = collections.Counter()
    br_set = set()
    for r in records:
        t = zh_only(r.get("title", ""))
        for w in bracket_tokens(r.get("title", "")):
            cnt[w] += 2
            br_set.add(w)
        for w in list(STOP):
            t = t.replace(w, " ")
        for seg in t.split():
            seg = seg.strip()
            if not 2 <= len(seg) <= 8:
                continue
            for n in (6, 5, 4, 3, 2):
                for k in range(0, len(seg) - n + 1):
                    g = seg[k:k + n]
                    if g and g not in STOP:
                        cnt[g] += 1

    picked = []
    # 更长的候选（≥5 字）更像完整名字，短碎片只要被它包含就别重复占位
    long_set = {g for g, n in cnt.items() if len(g) >= 5 and n >= 3}
    for g, n in cnt.most_common(80):
        if n < 2:
            break
        if not 2 <= len(g) <= 6:
            continue
        # 方括号里的名片已经被整体收回，就别再拆成碎片重复占位
        if any(g != p and g in p for p in br_set) or any(g != p and g in p for p in long_set):
            continue
        if any(j in g for j in JUNK):
            continue
        # 虚词/说明文碎片（"人须在""如需"）不是主体词
        if any(c in FILLER for c in g):
            continue
        if any(g in p or p in g for p in picked):
            continue
        picked.append(g)
        if len(picked) >= limit:
            break
    return [{"word": g, "n": cnt[g]} for g in picked]


def build_queries(slots, tokens, limit=4):
    """二跳词＝<主体词>+<科目>（都要求真的出现在标题里），年份仍然不进查询词。"""
    base = slots.get("subject") or "考公"
    forms = FORM_WORDS.get(slots.get("form") or "视频", ["系统课"])
    qs = []
    for tk in tokens[:3]:
        qs.append(f"{tk['word']} {base}")
    for fw in forms[:2]:
        qs.append(f"{base} {fw}")
    return qs[:limit]


# ---------------------------------------------------------------- 合并重排

def score_item(it, slots):
    s = 0.0
    if it["form"] == "视频":
        # "全集"只对课程有意义；标着"全套"的图书包不算讲得全
        if it["complete"] == "全集":
            s += 3
        elif it["complete"] == "缺讲":
            s -= 1
    if it["lectures"] >= 30:
        s += 2.5
    elif it["lectures"] >= 10:
        s += 1.5
    y = it["year"]
    if y and y >= CY:
        s += 2
    elif y == CY - 1:
        s += 0.5
    elif y and y <= CY - 2 and it["form"] != "真题":
        s -= 3
    want_y = slots.get("year") or 0
    # 真题/题库不按年份罚：老真题照样有用，年份只影响课程
    if want_y and y and it["form"] not in ("真题", "题库"):
        if y == want_y:
            s += 2
        elif y < want_y:
            s -= 1.5
    s += max(0, len(it["sources"]) - 1)
    if it["pan"] == "quark":
        s += 1
    if it["subject"] and it["subject"] == slots.get("subject"):
        s += 1
    if it["module"] and it["module"] == slots.get("module"):
        s += 1
    return round(s, 2)


CRAM = ("冲刺", "考前", "押题", "急救", "密卷", "预测", "最后")


def stage_of(it, slots):
    f = it["form"]
    t = it["title"]
    # 标题自带冲刺信号（考前/急救/押题）就归冲刺，别因为没写模块就塞进"基础"
    if any(w in t for w in CRAM):
        return "冲刺"
    if f in ("真题", "题库"):
        return "刷题"
    if f in ("时政", "范文", "押题"):
        return "冲刺"
    if f == "视频":
        return "专项" if it["module"] else "基础"
    if f == "文档":
        return "专项" if it["module"] else "基础"
    # 形式认不出的，靠标题说话，别一股脑塞进用户问的那个阶段
    if re.search(r"真题|试题|题库|刷题|5000\s*题|1000\s*题|模考|套题|母题", t):
        return "刷题"
    if re.search(r"系统课|精讲|全程班|基础班|入门|零基础", t):
        return "基础"
    return "专项" if it["module"] else (slots.get("stage") or "基础")


def evidence(it):
    """只写事实，不写评价。"""
    ev = []
    if it["complete"] == "全集":
        ev.append("标全集")
    elif it["complete"] == "缺讲":
        ev.append("标缺讲")
    if it["lectures"]:
        ev.append(f"{it['lectures']} 讲")
    if it["year"]:
        ev.append(f"{it['year']}")
    if len(it["sources"]) > 1:
        ev.append(f"{len(it['sources'])} 源共见")
    if it["pan"] == "quark":
        ev.append("夸克直链")
    return " · ".join(ev) or "未标"


def norm_title(t):
    """同一份东西被搬来搬去会带 [17]、(1)、123456_003557_ 这类前后缀，按归一化标题去重。"""
    s = (t or "").strip()
    s = re.sub(r"^\d{4,8}_\d{3,8}_", "", s)
    s = re.sub(r"^[\[【]\s*\d{1,4}\s*[\]】]\s*", "", s)
    s = re.sub(r"^\d{1,3}\s*[\.、]\s*", "", s)
    s = re.sub(r"[\(（\[【]\s*\d+\s*[\)）\]】]\s*$", "", s)
    s = re.sub(r"\s*[-—]\s*副本\s*$", "", s)
    s = re.sub(r"[\(（]\s*\d+\s*[\)）]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def merge_and_rank(all_records, slots):
    by_url = {}
    for r in all_records:
        title = r.get("title", "")
        key = norm_title(title) or r.get("_key") or r.get("url")
        if not key:
            continue
        if key in by_url:
            by_url[key]["sources"] = sorted(set(by_url[key]["sources"]) | set(r.get("sources") or []))
            continue
        sp = extract_specs(title)
        by_url[key] = dict(
            title=title, pan=r.get("pan", ""), url=r.get("url", ""),
            date=r.get("date", ""), sources=list(r.get("sources") or []),
            **sp
        )

    dropped = 0
    dropped_off = 0
    want_sub = (slots.get("subject") or "").strip()
    want_mod = (slots.get("module") or "").strip()
    items = []
    for it in by_url.values():
        if it["form"] == "视频" and it["year"] and it["year"] <= CY - 2:
            dropped += 1
            continue
        # 明显不是公考的东西（口才课、考研、中小学教辅）直接剔
        if any(w in it["title"] for w in OFF_TOPIC):
            dropped_off += 1
            continue
        # 科目写明了就不能拿别的科目凑数；模块同理，但认不出的（空）留着
        if want_sub and it["subject"] and it["subject"] != want_sub:
            dropped_off += 1
            continue
        if want_mod and it["module"] and it["module"] != want_mod:
            dropped_off += 1
            continue
        it["score"] = score_item(it, slots)
        it["stage"] = stage_of(it, slots)
        it["evidence"] = evidence(it)
        items.append(it)

    items.sort(key=lambda x: (-x["score"], -(x["year"] or 0), x["title"]))
    return items, dropped, dropped_off


STAGE_ORDER = ["基础", "专项", "刷题", "冲刺"]


def build_path(items, slots=None):
    primary = (slots or {}).get("stage") or "基础"
    order = [primary] + [s for s in STAGE_ORDER if s != primary]
    path = {k: [] for k in order}
    for it in items:
        st = it["stage"]
        if st not in path:
            st = "专项"
        if len(path[st]) >= 2:
            continue
        if any(x["title"] == it["title"] for x in path[st]):
            continue
        path[st].append({k: it[k] for k in ("title", "pan", "url", "evidence",
                                            "year", "module", "form", "complete", "score")})
    return path


# ---------------------------------------------------------------- 命令

def cmd_plan(a):
    p = {"ok": True, "tool": "plan"}
    p.update(intent(a.text))
    print(json.dumps(p, ensure_ascii=False, indent=1))


def cmd_harvest(a):
    pl = intent(a.text)
    recs = []
    total = 0
    for q in pl["queries"][:1]:
        d = call_radar(q, limit=25, verify=a.verify)
        recs += d.get("records") or []
        total = max(total, total_of(d))
    toks = harvest(recs)
    print(json.dumps({
        "ok": True, "tool": "harvest", "slots": pl["slots"],
        "first_query": pl["queries"][0], "found": total,
        "tokens": toks, "queries": build_queries(pl["slots"], toks),
    }, ensure_ascii=False, indent=1))


def cmd_run(a):
    pl = intent(a.text)
    slots = pl["slots"]
    if a.queries:
        q2 = [x.strip() for x in a.queries.split("|") if x.strip()]
        q1 = pl["queries"][:1]
        toks = []
    else:
        q1 = pl["queries"][:1]
        recs1 = []
        for q in q1:
            recs1 += call_radar(q, limit=25, verify=a.verify).get("records") or []
        toks = harvest(recs1)
        q2 = build_queries(slots, toks)

    all_recs = []
    searches = []
    for q in q1 + q2:
        d = call_radar(q, limit=a.limit, verify=a.verify)
        all_recs += d.get("records") or []
        searches.append({"q": q, "total": total_of(d),
                         "shown": len(d.get("records") or []), "error": d.get("error", "")})

    items, dropped, dropped_off = merge_and_rank(all_recs, slots)
    print(json.dumps({
        "ok": True, "tool": "run", "raw": a.text, "slots": slots,
        "harvest": toks, "searches": searches,
        "dropped_stale": dropped, "dropped_offtopic": dropped_off,
        "total_items": len(items),
        "path": build_path(items, slots),
        "items": items[:20],
    }, ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser(prog="gongkao")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("plan", cmd_plan), ("harvest", cmd_harvest), ("run", cmd_run)):
        p = sub.add_parser(name)
        p.add_argument("text")
        p.add_argument("--auto", action="store_true")
        p.add_argument("--queries", default="")
        p.add_argument("--limit", type=int, default=15)
        p.add_argument("--verify", action="store_true")
        p.set_defaults(func=fn)
    a = ap.parse_args()
    a.func(a)


if __name__ == "__main__":
    main()
