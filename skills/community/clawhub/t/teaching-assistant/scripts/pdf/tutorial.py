# -*- coding: utf-8 -*-
"""步骤 5.5：AI 生成《课前十分钟复习讲义》（可直接照讲的逐字讲稿）

输入：knowledge.json（上次模块 / 上次知识点 / 薄弱模块 / 复习计划骨架）
      questions.json（上次作业真题题干，作为讲什么的地面真值）
      analysis.json（summary：提交、签到、批改状态）
输出：tutorial.json（结构化讲稿：开场 → 分段时间块（逐字稿/板书/提问/易错）→ 随堂测 → 过渡语）

设计原则：
  · 只讲「上一次」的知识点（用户明确要求：课前十分钟讲不完历史累积）
  · 薄弱历史模块只做"一句话搭桥"，不占主线
  · 不编造分数、名单、数据；上次未批改时不许说"你们得分低"
  · AI 不可用 → 规则兜底（由知识点 detail 生成可念的讲稿，保证 PDF 不空）
"""
import json
import os
import re

from common import dump, load

AI_URL = "http://127.0.0.1:8018/v1/chat/completions"
AI_MODELS = ["sensenova-6.8-flash", "deepseek-flash", "kimi-k3"]

SYSTEM = (
    "你是一位高职院校人工智能通识课的一线教师，擅长把概念讲得让学生听懂。"
    "你的输出必须是纯 JSON，不要 Markdown 代码块、不要多余解释。"
)

PROMPT_TMPL = """请为下面这节《人工智能通识》写一份【课前十分钟复习讲义】，我要站在讲台上照着念。

## 数据事实（只能用它，不得编造分数、名单、数据）
- 班级：{clazz}
- 上次作业：{last_work}（{qnum} 题，{types}），{graded_txt}
- 上次作业所属模块：{last_module}
- 上次作业覆盖的知识点（这是本节要讲的主线）：
{kps}
- 上次签到未到：{absent}
- 历史薄弱模块（只做一句话搭桥，不占主线）：{weak}

## 上次作业真题题干（讲什么以此为准，术语要对得上）
{stems}

## 硬性要求
1. 主线只讲「{last_module}」这一块，别跑题去讲历史全部内容。
2. 逐字稿必须是能直接念出口的话：口语、短句、有"同学们""注意这里""我们来看"这种过渡，不要写"本部分阐述了……"这种书面报告腔。
3. 每个 block 的 script 写 3--5 段，每段 60--120 字，全文讲稿总字数不少于 1200 字。
4. 术语第一次出现给中英文（如 直方图 Histogram）。
5. 上次作业{graded_txt2}，所以不要说"你们这题得分低/大部分同学做错了"，改说"从题目设置看，容易卡在……"。
6. 每个 block 必须给：板书要点（≤4 条短句）、1 个提问 + 参考答案、1 条学生易错点 + 怎么纠正。
7. 时间分配严格 10 分钟，四个 block 合计 10 分钟（0--2 / 2--5 / 5--8 / 8--10）。
8. 结尾给 1 道随堂小测（30 秒能答完）+ 一句过渡到本节新课的话（留出"【本节新课】"占位，我上课前自己填）。
9. 另外把上次作业里的简答题逐条给"三句话答法"（答题骨架，每条不超过 60 字），我上课时可以直接照着提醒学生怎么答。

## 输出 JSON 结构（字段名严格照抄，不要加别的字段）
{{
  "opening": "开场逐字稿，60--100字，先报提交/签到情况再切知识点",
  "blocks": [
    {{
      "min": "0--2",
      "title": "分块标题（≤14字）",
      "goal": "学生听完能做到什么（一句话，≤30字）",
      "script": ["第一段逐字稿", "第二段", "第三段"],
      "board": ["板书要点1", "板书要点2"],
      "ask": {{"q": "提问", "a": "参考答案（老师自己看的）"}},
      "pitfall": {{"wrong": "学生容易错成什么", "right": "正确的理解/纠正话术"}},
      "sum": "本块一句话收束（可照念）"
    }}
  ],
  "quiz": {{"q": "随堂小测题", "a": "答案"}},
  "short_answers": [{{"q": "简答原题（照真题改写，不超20字）", "a": "三句话答法，不超60字"}}],
  "bridge": "过渡到本节新课的逐字稿，40--80字",
  "tips": ["讲课提示1（如时间不够可砍哪里）", "讲课提示2"]
}}
"""


def _ai(prompt, max_tokens=8000, temperature=0.6, retries=2, wait=10):
    """调本地中转。429（并发/配额限流）时按 wait 秒退避重试，仍失败再换模型。"""
    import time
    import requests
    last = None
    for model in AI_MODELS:
        body = {"model": model, "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt}],
            "max_tokens": max_tokens, "temperature": temperature,
            "enable_thinking": False}   # 思考模型必须关思考，否则 8000 token 全被 reasoning 吃掉，content 为 None
        for k in range(retries):
            try:
                r = requests.post(AI_URL, json=body, timeout=180)
                if r.status_code == 429:
                    print("  [AI] %s 限流(429)，%ds 后重试 %d/%d" % (model, wait, k + 1, retries))
                    time.sleep(wait)
                    continue
                r.raise_for_status()
                return r.json()["choices"][0]["message"]["content"].strip(), model
            except Exception as e:                              # 网络/结构错误，换下一个模型
                last = e
                print("  [AI] %s 不可用：%s" % (model, str(e)[:90]))
                break
        else:
            last = last or RuntimeError("429")
    print("  [AI] 全部模型失败（%s），改用已有/规则兜底讲稿" % str(last)[:90])
    return None, None


def _parse_json(txt):
    if not txt:
        return None
    t = txt.strip()
    t = re.sub(r"^```(?:json)?|```$", "", t).strip()
    i, j = t.find("{"), t.rfind("}")
    if i < 0 or j <= i:
        return None
    for candidate in (t[i:j + 1], re.sub(r",\s*([}\]])", r"\1", t[i:j + 1])):
        try:
            return json.loads(candidate)
        except Exception:
            continue
    return None


def _valid(d):
    if not isinstance(d, dict):
        return False
    bs = d.get("blocks")
    if not isinstance(bs, list) or len(bs) < 3:
        return False
    for b in bs:
        if not isinstance(b, dict) or not b.get("title") or not b.get("script"):
            return False
        if isinstance(b.get("script"), str):
            b["script"] = [b["script"]]
    return bool(d.get("opening"))


def _norm(d, K):
    """补齐缺失字段，保证 tex 渲染不炸。"""
    out = {"opening": str(d.get("opening") or "").strip(),
           "blocks": [], "quiz": d.get("quiz") or {},
           "bridge": str(d.get("bridge") or "").strip(),
           "tips": [str(x) for x in (d.get("tips") or [])][:4],
           "short_answers": [{"q": str(x.get("q", "")).strip(), "a": str(x.get("a", "")).strip()}
                             for x in (d.get("short_answers") or []) if isinstance(x, dict) and x.get("q")],
           "source": "AI", "model": d.get("_model", "")}
    for b in d.get("blocks") or []:
        sc = b.get("script") or []
        if isinstance(sc, str):
            sc = [sc]
        ask = b.get("ask") or {}
        if isinstance(ask, list) and ask:
            ask = ask[0] if isinstance(ask[0], dict) else {}
        pit = b.get("pitfall") or {}
        if isinstance(pit, list) and pit:
            pit = pit[0] if isinstance(pit[0], dict) else {}
        out["blocks"].append({
            "min": str(b.get("min") or "").replace("-", "--"),
            "title": str(b.get("title") or "").strip(),
            "goal": str(b.get("goal") or "").strip(),
            "script": [str(x).strip() for x in sc if str(x).strip()],
            "board": [str(x).strip() for x in (b.get("board") or []) if str(x).strip()][:5],
            "ask": {"q": str(ask.get("q") or "").strip(), "a": str(ask.get("a") or "").strip()},
            "pitfall": {"wrong": str(pit.get("wrong") or "").strip(),
                        "right": str(pit.get("right") or "").strip()},
            "sum": str(b.get("sum") or "").strip(),
        })
    return out


# ------------------------------------------------------------------ 规则兜底
_FALLBACK_SCRIPT = {
    0: ["来，上课前我们先花两分钟把上次作业过一遍。上次这道题是{work}，考的是{module}。",
        "先给结论：这块内容不难，但特别容易混。今天我只讲 {n} 个点，讲完你就能自己说出它们各自解决什么问题。",
        "没交的同学课后来找我，我们先往下讲。"],
    1: ["先看第一个点：{name}。记住它的作用就一句话——{detail}。",
        "我举个例子你们就懂了。你们手机拍照，暗的地方拍出来一片黑，这就是它要处理的问题。",
        "所以别背定义，记住三个关键词：是什么、解决什么问题、什么时候用。"],
    2: ["第二个点：{name}。它的关键是{detail}。",
        "考试里最容易出的是辨析题：它和上一个点有什么不一样？你们现在自己想三秒。",
        "区别在于目的不同——一个是指标，一个是手段。这个分清楚，选择题基本不会错。"],
    3: ["最后一个点：{name}。要点是{detail}。",
        "注意它的副作用，题目喜欢在这里下套：效果变好，但代价是什么？",
        "把这句话写下来：任何增强都是有代价的。这是这一块最容易拿分的一句话。"],
}


def _fallback(K, S, SQ=None):
    kps = K.get("last_kps") or []
    names = [k.get("name", "") for k in kps] or ["上次知识点"]
    mins = ["0--2", "2--5", "5--8", "8--10"]
    titles = ["上次作业讲评", "第一知识点：" + names[0],
              "第二知识点：" + (names[1] if len(names) > 1 else names[0]),
              "第三知识点：" + (names[2] if len(names) > 2 else names[-1])]
    blocks = []
    for i in range(4):
        kp = kps[min(i, len(kps) - 1)] if kps else {"name": "上次知识点", "detail": ""}
        tpl = _FALLBACK_SCRIPT[i]
        sc = [t.format(name=kp.get("name", ""), detail=kp.get("detail", ""),
                       work=K.get("last_work", "上次作业"),
                       module=K.get("last_module", ""), n=len(names))
              if "{" in t else t for t in tpl]
        blocks.append({
            "min": mins[i], "title": titles[i],
            "goal": "能用自己的话说清这一点的作用与适用场景",
            "script": sc,
            "board": [kp.get("name", ""), kp.get("detail", "")],
            "ask": {"q": "%s 是用来干什么的？" % kp.get("name", ""),
                    "a": kp.get("detail", "")},
            "pitfall": {"wrong": "把它和相邻概念混为一谈",
                        "right": "先问自己：它解决什么问题，再记名字"},
            "sum": "记住：%s —— %s。" % (kp.get("name", ""), kp.get("detail", "")),
        })
    return {"opening": "上课前十分钟，我们先复盘上次的 %s（%s），把最容易混的几个点捋清楚。"
                       % (K.get("last_work", "作业"), K.get("last_module", "")),
            "blocks": blocks,
            "quiz": {"q": "用一句话说出 %s 的作用。" % (names[0] if names else "上次知识点"),
                     "a": (kps[0].get("detail", "") if kps else "")},
            "bridge": "好，上次这块就到这儿。【本节新课】我们接着往下走。",
            "tips": ["AI 不可用，本讲义为规则兜底版：只剩下骨架，建议恢复 AI 后重跑 tutorial 步骤"],
            "short_answers": [{"q": t[:18], "a": "先给作用/定义，再举一个场景，最后说一句适用条件"}
                              for t in (SQ or [])[:5]],
            "source": "rule", "model": ""}


def _short_stems(Q, K):
    """从真题题干里挑出简答题（兜底速答卡用）。"""
    q = (Q or {}).get(K.get("last_work", ""), {}) or {}
    keys = ("简", "简述", "说说", "谈谈", "举例", "区别", "缺点", "作用", "用途", "适合", "怎么")
    return [str(t) for t in (q.get("stems") or []) if any(w in str(t) for w in keys)]


# ------------------------------------------------------------------ 入口
def build_prompt(K, Q, S, clazz):
    lw = K.get("last_work", "")
    q = (Q or {}).get(lw, {}) or {}
    kps = "\n".join("  - %s：%s" % (k.get("name", ""), k.get("detail", ""))
                    for k in (K.get("last_kps") or [])) or "  - （未配置）"
    weak = "、".join("%s（%.1f分）" % (w["name"], w["avg"]) for w in (K.get("weak_modules") or [])) or "无"
    stems = "\n".join("  %d) %s" % (i + 1, s) for i, s in enumerate((q.get("stems") or [])[:14])) or "  （未抓到题干）"
    graded = bool(S.get("last_graded"))
    return PROMPT_TMPL.format(
        clazz=clazz, last_work=lw or "上次作业", qnum=q.get("questionNum", 0),
        types="、".join(q.get("types") or []) or "题型未知",
        graded_txt=("已批改，均分 %.2f" % S.get("last_avg", 0)) if graded else "尚未批改（无分数）",
        graded_txt2="已批改" if graded else "还没批改",
        last_module=K.get("last_module", ""), kps=kps,
        absent="、".join(S.get("last_absent") or []) or "无",
        weak=weak, stems=stems)


def run(course, clazz, outdir, **kw):
    K = load(os.path.join(outdir, "knowledge.json"), {}) or {}
    Q = load(os.path.join(outdir, "questions.json"), {}) or {}
    A = load(os.path.join(outdir, "analysis.json"), {}) or {}
    S = A.get("summary", {}) or {}

    # 复用：同一份上次作业的合格讲稿直接沿用（AI 限流时不至于退回骨架）
    old = load(os.path.join(outdir, "tutorial.json"), None)
    if not kw.get("force") and _valid(old) and old.get("meta", {}).get("last_work") == K.get("last_work"):
        n = sum(len(x) for b in old["blocks"] for x in b["script"]) + len(old.get("opening", ""))
        print("  [skip] 复用已有讲稿 tutorial.json（逐字稿 %d 字，加 --force 重新生成）" % n)
        return os.path.join(outdir, "tutorial.json")

    prompt = build_prompt(K, Q, S, clazz)
    print("  生成讲稿：%s · %s（%d 知识点 / %d 题干）"
          % (K.get("last_work", "?"), K.get("last_module", "?"),
             len(K.get("last_kps") or []), len((Q.get(K.get("last_work", ""), {}) or {}).get("stems") or [])))
    txt, model = _ai(prompt)
    data = _parse_json(txt)
    if _valid(data):
        data["_model"] = model or ""
        t = _norm(data, K)
        words = sum(len(x) for b in t["blocks"] for x in b["script"]) + len(t["opening"])
        print("  [AI] %s 生成成功：%d 块 / 逐字稿约 %d 字" % (model, len(t["blocks"]), words))
        if words < 700:                                        # AI 偷懒 → 用兜底补齐太短的块
            print("  [warn] 讲稿偏短（%d 字），建议重跑" % words)
    else:
        # AI 失败时不要用骨架覆盖已有一份合格讲稿（同一次作业）
        if _valid(old) and (old.get("source") or "AI") == "AI":
            print("  [keep] AI 不可用，保留已有讲稿（%d 块），不降级覆盖"
                  % len(old.get("blocks") or []))
            return os.path.join(outdir, "tutorial.json")
        t = _fallback(K, S, _short_stems(Q, K))
        print("  [AI] 解析失败，使用规则兜底")

    t["meta"] = {"course": course, "clazz": clazz,
                 "last_work": K.get("last_work", ""),
                 "last_module": K.get("last_module", ""),
                 "last_graded": bool(S.get("last_graded"))}
    path = dump(t, os.path.join(outdir, "tutorial.json"))
    print("  → " + path)
    return path
