# -*- coding: utf-8 -*-
"""runtime — 运行时工具层（v6.0.0 major·薄壳化收官）。

职责单一：修订日志/输出分发（build_revision_log/write_output）、深改建议
（build_suggestions/_ADVICE）、线索提示（build_hints）、批量断点状态机
（BATCH_STATE 家族）、风格画像（STYLE_BANDS/style_profile）、词表审计
（audit_patterns）、CLI 统一入口（cli_entry）。

hxt_core 保留同名薄再导出——api 契约零变化。依赖：scanner（scan）、
docx_layer（write_docx）、patterns_loader（load_patterns）、errors（fail/
CliError）——全部单向，无 hxt_core 反向依赖（AST 闸）。
"""
import json
import os
import re
import sys
import time
import unicodedata

from errors import fail, CliError
from docx_layer import write_docx
from patterns_loader import load_patterns
from scanner import (scan, split_sentences, count_units, detect_sections,
                     LEVEL_MID_THRESHOLD, LEVEL_HIGH_THRESHOLD,
                     LEVEL_MAX_THRESHOLD, VERDICT_WORK_THRESHOLD)


def _ver():
    """引擎版本懒取（v6.0.0）：工作单/修订记录头运行时才取——
    runtime 由 hxt_core 再导出，模块级反向 import 会环。"""
    import hxt_core
    return hxt_core.__version__

def build_revision_log(applied, removed, source=""):
    """修订记录构建（v1.6.0 --track）：机械清理层做过的每一处修改。

    返回 (markdown_str, json_obj)。与 compare 的 diff 互补：
    diff 对比任意两稿；本记录审计工具自身的修改行为。
    """
    import datetime as _dt
    entries = []
    for note, n in (applied or {}).items():
        entries.append({"kind": "replace", "rule": note, "count": n})
    for x in (removed or []):
        entries.append({"kind": "delete" if not x.get("kept") else "flag",
                        "text": x.get("text", ""), "reason": x.get("reason", "")})
    md = ["# 修订记录（paper-rewriter v%s）" % _ver(), ""]
    if source:
        md.append("来源: %s" % source)
    md.append("生成时间: %s" % _dt.datetime.now().strftime("%Y-%m-%d %H:%M"))
    md.append("")
    rep = [e for e in entries if e["kind"] == "replace"]
    dele = [e for e in entries if e["kind"] == "delete"]
    flag = [e for e in entries if e["kind"] == "flag"]
    if rep:
        md.append("## 替换类修复")
        for e in rep:
            md.append("- %s ×%d" % (e["rule"], e["count"]))
    if dele:
        md.append("## 整句删除")
        for e in dele:
            md.append("- [%s] %s" % (e["reason"], e["text"]))
    if flag:
        md.append("## 标记待审（未自动删除）")
        for e in flag:
            md.append("- [%s] %s" % (e["reason"], e["text"]))
    if not entries:
        md.append("无修改记录。" + ("（--rewrite 模式：机械清理层未参与，仅守卫复核）"
                                   if "rewrite" in (source or "") else ""))
    md.append("")
    if any(str(e.get("rule", "")).startswith("深改档:") for e in entries):
        md.append("口径: 含 --deep 深改档确定性句式转换（见上）；其余黑话/节奏仍由 agent 深改。")
    else:
        md.append("口径: 机械清理层仅做语法安全修复；黑话/八股/节奏由 agent 按指南深改，"
                  "不在本记录范围内。")
    return "\n".join(md), {"entries": entries, "generated": _dt.datetime.now().isoformat(timespec="seconds")}


# 论文章节标题模式（中英双语；行首匹配，标题行 ≤40 字符）
# 标题行加严（v1.7.0）：行内不得含句末标点/句中冒号带内容——排除
# 「方法：回顾性分析…」结构式摘要标签行与「Results are shown in Table 1.」
# 这类以句号结尾的正文句；编号前缀支持「1 引言」「2. Methods」「3.1 数据」。
def write_output(text, path, src_path=None):
    """改稿落盘分发（v4.4.0）：路径以 .docx 结尾→write_docx；否则 UTF-8 文本。
    pipeline/transform/compare 的 -o 共用——Word 工作流闭环只需换输出后缀。"""
    if path.lower().endswith(".docx"):
        return write_docx(text, path, src_path=src_path)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    return path


# 修订建议工作单：把诊断升级为可执行的结构化建议（工具不代写，诚信位置不变）
_ADVICE = {
    "zh_jargon": ("黑话替换", "按词表建议替换；句子塌了就重写整句（指南第 2 步）"),
    "zh_eightleg": ("模板结构", "删仪式感开场/拆投票式列举（指南第 1 步）"),
    "zh_trans": ("翻译腔", "改为直接陈述（指南第 1/5 步）"),
    "zh_jargon_struct": ("空泛排比", "拆成散句或单点讲透；有信息增量的递进不必拆（指南第 3 步）"),
    "zh_punct": ("标点", "半角→全角（transform.py 可自动处理）"),
    "en_vocab": ("AI 高频词", "换更小的词；句子塌了就重写（EN 指南第 1 步）"),
    "en_inflation": ("意义拔高", "删除框架，直接说事实（EN 指南第 2 步）"),
    "en_copula": ("系动词回避", "改回 is/are 直接陈述（EN 指南第 1 步）"),
    "en_promo": ("宣传腔", "删营销形容词，给可核对的事实（EN 指南第 2 步）"),
    "en_vague": ("模糊归因", "给出处、引用或删除该说法（EN 指南第 5 步）"),
    "en_ing": ("-ing 尾挂", "改成独立句或删除（EN 指南第 4 步）"),
    "en_para": ("负向平行句", "拆成两个平铺陈述（EN 指南第 3 步）"),
    "en_chal": ("挑战/展望公式段", "删公式，写具体判断（EN 指南第 7 步）"),
    "en_filler": ("填充短语", "transform.py 可自动处理大部分"),
    "en_opening": ("套路开场", "删仪式感开场句，直接进入论点；万能框架换成具体陈述（EN 指南第 1/2 步）"),
    "en_hedge": ("结构性对冲", "删「It is important to note that」类框架，让主张自己站住；动词短语换直述动词（EN 指南第 2/5 步）"),
    "en_symmetry": ("三连同构", "三连并列拆成两点或换长度不一的散句；镜像收尾改为具体结论（EN 指南第 3 步）"),
    "en_dash": ("em-dash 过载", "大部分破折号改逗号/括号/分号；全文留一两处最有力的（transform -a 可降噪）"),
    "en_paraopen": ("段落开头均匀化", "框架化副词开头的段落过多——部分段落直接以内容起句，让节奏错落（EN 指南第 4 步）"),
    "zh_dash": ("「——」滥用", "句间连接改句号/分号；解释性插入全文留一两处最有力的即可"),
    "zh_paraopen": ("段落开头公式化", "「随着…的发展」类开场段落过多——部分段落直接以内容起句；段落衔接靠逻辑不靠套语（指南第 1/4 步）"),
    "markdown": ("Markdown 残留", "transform.py 可自动处理"),
}


def build_suggestions(orig, r, guide):
    """诊断 → 结构化修订工作单（markdown 字符串）。"""
    lines = ["# 修订建议工作单（paper-rewriter v%s）" % _ver(), "",
             "> 本单只给建议、不代改原文；逐条采纳后务必跑 `verify.py` 守卫完整性，"
             "再跑 `compare.py` 复核。完整方法论见 `%s`。" % guide, ""]
    lines.append("模式: %s | 语言: %s | 特征分: %d [%s]%s" % (
        r.get("profile"), r.get("lang"), r["score"], r["level"],
        "  ⚠ 含模型残留，先跑 transform.py 清理" if r["critical_hit"] else ""))
    lines.append("")
    if not r["categories"]:
        lines.append("未发现明显特征。")
        lines.append("")
    idx = 0
    for cid, c in sorted(r["categories"].items(),
                         key=lambda kv: -kv[1]["count"] * kv[1]["weight"]):
        title, advice = _ADVICE.get(cid, (c["label"], "按指南相应章节处理"))
        idx += 1
        lines.append("## %d. %s（%d 处）" % (idx, title, c["count"]))
        lines.append("处理原则: %s" % advice)
        for smp in c["samples"][:5]:
            lines.append("- %s" % smp)
        lines.append("")
    st = r.get("stats") or {}
    cv = st.get("burstiness_cv")
    if cv is not None:
        lines.append("## 节奏提示")
        lines.append("- 句长变异系数 %.2f%s；连续长句后刻意插短句，段落长短错开。"
                     % (cv, "（偏均匀）" if cv < 0.45 else "（自然区间）"))
        lines.append("")
    lines.append("---")
    lines.append("诚实口径: 本工作单基于本地启发式风格诊断，不构成对任何外部评审结果的承诺。")
    return "\n".join(lines)


# v5.30.0 模块化一期：词表加载层拆至 patterns_loader（行为等价；api 契约不变）
def build_hints(text, r, profile="academic"):
    """处置建议引擎（v2.4.0，errorHandling 处方）：按本次扫描结果给 1-3 条
    「下一步怎么做」的具体建议（至多 4 条）——每条都指向本工具箱内的可执行命令。

    只做提示（报告尾部「处置提示」+ JSON hints 字段），不改变任何判定。"""
    hints = []
    if r.get("critical_hit"):
        hints.append("命中模型残留硬特征——先跑 transform.py <文件> -o 清理稿.txt，再复核清理稿")
    if (r.get("categories", {}).get("zh_eightleg", {}).get("count", 0) > 0
            and len(hints) < 4):
        hints.append("命中句首八股——加 --deep 可确定性删除句首套话/合并「不仅…而且」"
                     "（零信息损失，操作进 --track 可审计）")
    if r.get("score", 0) >= LEVEL_MID_THRESHOLD:
        hints.append("深改排序：python scripts/plan.py <文件> -o plan.md 生成句级优先级计划（先改贡献最大的句子）")
    guards = r.get("guards_applied") or []
    if guards:
        hints.append("守卫已豁免正当用法 %d 处；若仍有领域术语误报：learn_guards.py from-text 术语 样本.txt 固化守卫（升级不丢）" % len(guards))
    if profile == "academic" and not r.get("chunked") \
            and r.get("score", 0) >= LEVEL_MID_THRESHOLD:
        kinds = {k for k, _, _ in detect_sections(text)}
        soft = sum(c["count"] for cid, c in r.get("categories", {}).items()
                   if cid in ("zh_punct", "markdown", "zh_trans"))
        hard = sum(c["count"] for cid, c in r.get("categories", {}).items()
                   if cid in ("zh_eightleg", "zh_jargon", "zh_jargon_struct", "en_vocab"))
        if kinds == {"body"} and soft > hard:
            hints.append("未识别到论文章节且特征以标点/翻译腔为主——非论文文体（博客/公文/通知）可加 --profile general 降权八股/翻译腔信号（半角标点/排版残留请先 transform.py 清理）")
    return hints


BATCH_STATE_NAME = ".pr_batch_state.json"


def batch_state_path(root):
    return os.path.join(root, BATCH_STATE_NAME)


def batch_state_fingerprint(fp):
    """文件指纹 [size, mtime]：resume 时用它判断「文件是否还是上次那个」。
    拿不到 stat 返回 None（调用方视为未完成，重跑）。"""
    try:
        st = os.stat(fp)
        # mtime_ns（v3.7.0 审计 P1）：秒级 mtime + 同尺寸改写会误复用——
        # 纳秒粒度把同秒窗口关掉
        return [st.st_size, st.st_mtime_ns]
    except OSError:
        return None


def batch_state_load(root):
    """读状态文件。结构 = {"kinds": {kind: {"files": {fn: 记录}}}}——
    detect/pipeline 各占一个 kind 分区，互不覆盖（v3.7.0）。
    旧扁平结构或损坏文件一律按空白处理。"""
    try:
        with open(batch_state_path(root), "r", encoding="utf-8") as f:
            st = json.load(f)
        if isinstance(st, dict) and isinstance(st.get("kinds"), dict):
            return st
    except (OSError, ValueError):
        pass
    return {"kinds": {}}


def batch_state_save(root, state):
    tmp = batch_state_path(root) + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
        os.replace(tmp, batch_state_path(root))
        return True
    except OSError:
        return False


def batch_resume_prepare(root, resume, kind="", row_len=None):
    """进入批量循环前调用：返回 (done_map, state)。

    done_map = {fn: row}——仅当 resume=True 且本 kind 分区内记录为 done 且
    指纹与当前文件一致才收录。kind 分区（v3.7.0 机制）：detect 与 pipeline
    行结构不同（detect=[fn,int,str,bool,str] / pipeline=[fn,str×4]），共用
    单一分区会跨 CLI 复用错误 schema；分区后各 CLI 只重置/读写自己的分区，
    交叉运行互不覆盖进度。row_len 双保险校验行长度。"""
    state = batch_state_load(root)
    own = state["kinds"].get(kind)
    if not isinstance(own, dict) or not isinstance(own.get("files"), dict):
        own = {"files": {}}
    if not resume:
        own = {"files": {}}          # 非续传：只重置本 kind 分区，不动别的 CLI
    state["kinds"][kind] = own
    done = {}
    if resume:
        for fn, rec in own["files"].items():
            fp = os.path.join(root, fn)
            if (isinstance(rec, dict) and rec.get("status") == "done"
                    and isinstance(rec.get("row"), list)
                    and (row_len is None or len(rec["row"]) == row_len)
                    and os.path.isfile(fp)
                    and batch_state_fingerprint(fp) == rec.get("fp")):
                done[fn] = rec["row"]
    return done, state


def batch_state_store(state, root, fn, fp, status, row, kind=""):
    """把单文件结果写进本 kind 分区并整文件原子落盘——每文件一次，
    中断最多丢当前文件。返回落盘是否成功（失败仅提示，不抛异常）。

    并发隔离（v4.0.0：批量并发场景此前无隔离，本版起并发文件互不串写）：
    写入前在文件锁（.pr_batch_state.json.lock，flock 独占）内重读最新状态并
    合并本条记录——两个批处理进程跑同一目录不再互相覆盖对方的进度
    （先前是各自内存快照整文件回写，后写者抹掉先写者）。Windows 无
    fcntl 时退化为无锁（单用户场景可接受，行为同 v3.x）。"""
    try:
        import fcntl
    except ImportError:
        fcntl = None
    record = {
        "status": status,
        "fp": batch_state_fingerprint(fp),
        "row": list(row),
        "ts": int(time.time()),
        "tool": "paper-rewriter %s" % _ver()}
    lock_path = batch_state_path(root) + ".lock"
    try:
        if fcntl is not None:
            lf = open(lock_path, "w")
            try:
                fcntl.flock(lf, fcntl.LOCK_EX)
                fresh = batch_state_load(root)
                fresh.setdefault("kinds", {}).setdefault(
                    kind, {"files": {}}).setdefault("files", {})[fn] = record
                ok = batch_state_save(root, fresh)
            finally:
                fcntl.flock(lf, fcntl.LOCK_UN)
                lf.close()
            return ok
    except OSError:
        pass  # 锁失败退化：无锁直写（同 v3.x 行为）
    own = state["kinds"].setdefault(kind, {"files": {}})
    own.setdefault("files", {})[fn] = record
    return batch_state_save(root, state)


# ---------------------------------------------------------------------------
# 风格画像（v2.6.0 stylecheck.py 的引擎）：style_guide 七步法的量化自查。
# 阈值用 dev 仓库四语料校准（AI 语料 vs 人写语料的实测分离度见 tests/v260）：
#   黑话密度（每千字）：人写 0.0 / AI 17-37 → <=0.5 自然，>3 偏机器
#   句长 CV：与 _score 的 burstiness 同源（<0.30 偏机器，>0.45 自然）
#   开场词占比/连续同开场：句数>=8 才判（短文本统计无意义）
# 阈值只做「观察提示」不改评分——分数仍归 scan，画像归指南执行验收。
# ---------------------------------------------------------------------------
STYLE_BANDS = {
    # 句长带集中度（v2.8.0 统计通道实验定案：373 文件实测分离度最强；
    # 规整文体——文献摘要等——也会偏高，文案必须带此限定）
    "band_conc": [(0.55, "自然"), (0.65, "观察")],   # >0.65 偏机器
    "jargon_1k": [(0.5, "自然"), (3.0, "观察")],      # >3.0 偏机器
    # sent_cv 是「越小越机器」的反向指标：<=0.30 偏机器，(0.30,0.45] 观察，>0.45 自然
    "sent_cv": [(0.30, "偏机器"), (0.45, "观察"), (float("inf"), "自然")],
    "opener_top": [(0.15, "自然"), (0.25, "观察")],   # >0.25 偏机器
    "opener_streak": [(2, "自然"), (3, "观察")],      # >=3 偏机器
}


def _band(name, value):
    for threshold, label in STYLE_BANDS[name]:
        if value <= threshold:
            return label
    return "偏机器"


def style_profile(text):
    """风格画像（v2.6.0）：段落级量化指标 + 逐项档位 + 指南锚点。

    返回 dict：
    {
      "n_paras", "n_sents",
      "global": {metric: {"value":…, "band":…}},
      "paras": [{"idx", "chars", "sents", "jargon_hits", "worst_sample"}…],
      "worst_paras": [段号…]  按黑话命中降序前 3，
      "advice": [指南锚点…]
    }
    口径：画像只做「验收放大镜」（哪个段落、哪类特征还剩多少），不改评分；
    阈值带出自 dev 仓库四语料校准，短文本（<8 句）的多样性指标不判档。
    """
    r = scan(text)
    jargon_ids = ("zh_jargon", "zh_eightleg", "zh_jargon_struct",
                  "en_vocab", "en_opening")
    jargon_total = sum(r["categories"].get(k, {}).get("count", 0) for k in jargon_ids)
    sents = [s for s in split_sentences(text) if len(s.strip()) >= 2]
    lens = [len(s) for s in sents]
    mean = sum(lens) / max(1, len(lens))
    var = sum((x - mean) ** 2 for x in lens) / max(1, len(lens))
    sent_cv = (var ** 0.5) / mean if mean else 0.0
    openers = [s.strip()[:2] for s in sents]
    from collections import Counter as _C
    c = _C(openers)
    top_ratio = (c.most_common(1)[0][1] / len(openers)) if openers else 0.0
    streak = best = 1 if openers else 0
    for i in range(1, len(openers)):
        streak = streak + 1 if openers[i] == openers[i - 1] else 1
        best = max(best, streak)
    enough = len(sents) >= 8

    # 段落级黑话定位（复用一次逐段 scan 的类别样本）
    paras_out = []
    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    for i, para in enumerate(paras, 1):
        pr = scan(para)
        hits = sum(pr["categories"].get(k, {}).get("count", 0) for k in jargon_ids)
        worst = ""
        for k in jargon_ids:
            smp = pr["categories"].get(k, {}).get("samples") or []
            if smp:
                worst = smp[0]
                break
        paras_out.append({"idx": i, "chars": len(para.strip()),
                          "sents": len([s for s in split_sentences(para) if s.strip()]),
                          "jargon_hits": hits, "worst_sample": worst[:40]})

    band_med = sorted(lens)[len(lens) // 2] if lens else 0
    band_conc = ((sum(1 for x in lens if abs(x - band_med) <= 0.3 * band_med) / len(lens))
                 if (lens and band_med) else 0.0)

    def g(name, value, judge=True):
        return {"value": value, "band": _band(name, value) if judge else "—（样本不足）"}

    gp = {
        "jargon_1k": g("jargon_1k", round(jargon_total / max(1, len(text)) * 1000, 2)),
        # sent_cv 与 _structural_stats 同口径：n>=8 才判
        "sent_cv": g("sent_cv", round(sent_cv, 3), judge=enough),
        "band_conc": g("band_conc", round(band_conc, 3), judge=enough),
        "opener_top": g("opener_top", round(top_ratio, 3), judge=enough),
        "opener_streak": g("opener_streak", best, judge=enough),
    }
    worst_paras = [p["idx"] for p in sorted(paras_out, key=lambda x: -x["jargon_hits"])
                   if p["jargon_hits"] > 0][:3]
    advice = []
    if gp["jargon_1k"]["band"] != "自然":
        advice.append("黑话/八股残留：指南第 1-2 步（黑话替换 + 骨架模板删除）；"
                      "重点段落 %s" % (worst_paras or "—"))
    if gp["sent_cv"]["band"] == "偏机器":
        advice.append("句长过于均匀：指南第 4 步（节奏）——长句后刻意插短句")
    if enough and gp["opener_top"]["band"] == "偏机器":
        advice.append("句首开场词高度重复：指南第 1 步（拆仪式感开场/换开场方式）")
    advice.append("深改后验收闭环：stylecheck.py 改前 改后 --compare 看画像差值；"
                  "改稿过 verify.py 守卫后重跑本命令确认档位回落")
    # v3.1.0 统计面板（信息性扩展，不判档、不改评分、不进 advice）：
    # TTR/虚词比例/句长分位——把 v2.8.0 统计通道实验的口径开放给自查。
    zh_chars = re.findall(r"[\u4e00-\u9fff]", text)
    en_words = [w.lower() for w in re.findall(r"[A-Za-z]+", text)]
    _ZH_FUNC = set("的了着呢吗吧啊呀哦嘛么之乎者与其并且但是然而因为所以如果虽然"
                   "因此于是还也都就很便才又再通过进行对于作为由于")
    _EN_FUNC = set(("the of and to a in is are was were be been that this it as "
                    "for with on at by from not or an we their such can may").split())
    ttr_zh = (len(set(zh_chars)) / len(zh_chars)) if zh_chars else None
    ttr_en = (len(set(en_words)) / len(en_words)) if en_words else None
    func_zh = (sum(1 for c in zh_chars if c in _ZH_FUNC) / len(zh_chars)) if zh_chars else None
    func_en = (sum(1 for w in en_words if w in _EN_FUNC) / len(en_words)) if en_words else None
    qs = {}
    if lens:
        sl = sorted(lens)
        def _p(q):
            i = min(len(sl) - 1, max(0, int(round(q * (len(sl) - 1)))))
            return sl[i]
        qs = {"p25": _p(0.25), "p50": _p(0.50), "p75": _p(0.75), "p90": _p(0.90)}
    stats_panel = {
        "ttr_zh": round(ttr_zh, 3) if ttr_zh is not None else None,
        "ttr_en": round(ttr_en, 3) if ttr_en is not None else None,
        "func_ratio_zh": round(func_zh, 3) if func_zh is not None else None,
        "func_ratio_en": round(func_en, 3) if func_en is not None else None,
        "sent_len_quantiles": qs,
        "note": "统计面板为信息性口径（v2.8.0 统计通道实验延伸），不判档不改评分，"
                "更不是检测结论；TTR=字符/词汇丰富度；虚词比例为字符级近似口径"
                "（多字虚词按字计入，比例系统性偏高，只看前后趋势别看单值）；"
                "常见学术散文参考带：ttr_zh 约 0.35-0.65、func_ratio_zh 约 0.12-0.22；"
                "用 stylecheck --compare 看两侧差值最直观",
    }

    return {"n_paras": len(paras_out), "n_sents": len(sents),
            "global": gp, "paras": paras_out,
            "worst_paras": worst_paras, "advice": advice,
            "stats": stats_panel}


# 未受限贪婪量词构型（v2.6.0 audit_patterns 检测器；正负对照见 tests/v260）：
# 通配上的贪婪量词且未惰性化。[^^n^^r] 分支用双反斜杠匹配模式文本里的
# 字面 backslash-n/backslash-r 两字符序列（单反斜杠会编译成真实控制字符）。
_RISKY_QUANT = re.compile(r"(?:\.[*+]|\[\\s\\S\][*+]|\[\^\\n\\r\][*+])(?![?])")

def audit_patterns(verbose=False):
    r"""词表模式审计（v2.6.0，errorHandling 处方「灾难性回溯显式兜底」）。

    逐条检查 patterns_*.json 全部正则中的未受限量化符——`.*`/`.+`/`[\s\S]*`
    这类作用于通配的贪婪量词（无 `?` 惰性化）是灾难性回溯的典型构型；
    本词表的设计规范是有界量词（如 `.{0,200}?`），审计是防未来新增模式
    踩线的机制网。返回 (总数, 告警列表)；有告警即 stderr 提示，
    verbose=True 时逐条列出。供测试与发布链调用。"""
    total, warns = 0, []
    risky = _RISKY_QUANT
    for lang in ("zh", "en"):
        pats = load_patterns(lang)
        for key in ("model_artifacts", "chatbot_artifacts", "knowledge_cutoff",
                    "regex_signals"):
            for item in (pats.get(key) or []):
                total += 1
                pat = item.get("pattern", "")
                if risky.search(pat):
                    warns.append("%s/%s: %s" % (lang, key, pat[:60]))
        for entry in (pats.get("vocabulary") or []):
            total += 1  # 词表项是字面量+\b，无回溯面
    if warns:
        sys.stderr.write("警告: %d 条模式含未受限贪婪量词，存在回溯风险：\n" % len(warns))
        for w in (warns if verbose else warns[:3]):
            sys.stderr.write("  %s\n" % w)
    return total, warns


def cli_entry(main_fn):
    """集中式 CLI 入口（v2.5.0）：UTF-8 输出 + 统一异常 → 两行中文 + exit 2。

    SystemExit 原样穿透——各脚本语义化退出码（verify 0/1/2、--exit-verdict）
    不受影响。所有 scripts/*.py 的 __main__ 块统一为 hxt_core.cli_entry(main)。
    """
    import sys as _s
    try:
        try:
            _s.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
        main_fn()
    except SystemExit:
        raise
    except CliError as e:
        print("错误: %s" % e, file=_s.stderr)
        if e.hint:
            print("处置建议: %s" % e.hint, file=_s.stderr)
        _s.exit(2)
    except ValueError as e:
        # 引擎层参数/编码类错误（消息本身已中文并多自带处置建议）
        print("错误: %s" % e, file=_s.stderr)
        _s.exit(2)
    except OSError as e:
        print("错误: 文件/系统操作失败——%s" % e, file=_s.stderr)
        print("处置建议: 检查文件路径与权限；路径含空格请加引号；"
              "Windows 路径分隔符用 \\ 或 /", file=_s.stderr)
        _s.exit(2)
    except KeyboardInterrupt:
        print("已中断（Ctrl+C）", file=_s.stderr)
        _s.exit(130)


