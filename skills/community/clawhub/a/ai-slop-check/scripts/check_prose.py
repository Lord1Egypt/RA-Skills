#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_prose · AI 味检查（独立可复用 skill）

职责：扫文案里的「AI 味」特征 —— 句式、黑话词、结构，标出可疑处。
参考 humanizer（Wikipedia Signs of AI writing）的 24 类模式，
但补上了中文互联网特有的 AI 味特征（伪精确数字、黑话词、破折号、上一秒下一秒等），
这些是英文词表覆盖不到的。

设计原则（判断层产品化 · 能力积木）：
  1. 独立可复用 —— 不依赖 pipeline，单拎出来能跑。
  2. 规则进规则库 —— 特征不写死在代码里，读 rules.yaml（单一事实源 A 侧）。
  3. 可自我更新 —— 每周轮询发现新 AI 味，往 rules.yaml 加，不用改代码。
  4. 宁缺毋滥 —— 只报「够明显」的，拿不准的不硬报，避免误伤作者自己的文风。

用法：
  python3 check_prose.py <草稿.md>
  python3 check_prose.py <草稿.md> --rules <path>
  python3 check_prose.py <草稿.md> --json
  python3 check_prose.py <草稿.md> --semantic --json   # 第2层：语义候选句预筛（判卷见 SKILL.md）

退出码：
  0  = 未发现 AI 味（或仅 P2 轻微提示）
  1  = 发现 P0/P1 级 AI 味，建议人工过一遍
  -1 = 运行出错
"""

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

LEVEL_RANK = {"P0": 0, "P1": 1, "P2": 2}


def load_rules(rules_path: Path) -> dict:
    if not rules_path.exists():
        return {}
    text = rules_path.read_text(encoding="utf-8")
    if yaml is not None:
        try:
            return yaml.safe_load(text) or {}
        except Exception:
            pass
    try:
        return json.loads(text)
    except Exception:
        return {}


def check_patterns(text: str, rules: dict) -> list[dict]:
    hits = []
    for p in rules.get("patterns", []):
        pid = p.get("id", "")
        pat = p.get("pattern", "")
        if not pat:
            continue
        threshold = int(p.get("threshold", 1))
        matches = list(re.finditer(pat, text))
        n = len(matches)
        if n >= threshold:
            snippets = [m.group(0) for m in matches[:5]]
            hits.append({
                "kind": "句式",
                "id": pid,
                "matched": " / ".join(snippets),
                "count": n,
                "why": p.get("why", ""),
                "suggest": p.get("suggest", ""),
                "level": p.get("level", "P2"),
            })
    return hits


def check_keywords(text: str, rules: dict) -> list[dict]:
    hits = []
    for g in rules.get("keywords", []):
        words = g.get("words", [])
        threshold = int(g.get("threshold", 1))
        found = [w for w in words if w in text]
        if len(found) >= threshold:
            hits.append({
                "kind": "词汇",
                "id": g.get("group", ""),
                "matched": " / ".join(found),
                "count": len(found),
                "why": g.get("why", ""),
                "suggest": g.get("suggest", ""),
                "level": g.get("level", "P2"),
            })
    return hits


def check_structural(text: str, rules: dict) -> list[dict]:
    """结构层检查：段落均匀度 + 结尾升华 + 句长/引语/标点多样性。"""
    hits = []
    body = text.strip()
    if not body:
        return hits

    # 按空行切段落（跳过标题/代码块）
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    paras = [p for p in paras if not p.startswith("#") and not p.startswith("```")]

    # 公共语料：正文全文 + 句子切分（句长/长句缺失等规则共用）
    body_text = "".join(paras)
    sentences = [s0.strip() for s0 in re.split(r"[。！？?!]", body_text) if s0.strip()]
    clean_len = len(re.sub(r"\s", "", body_text))

    for s in rules.get("structural", []):
        sid = s.get("id", "")
        if sid == "uniform-paragraphs" and len(paras) >= 4:
            lens = [len(re.sub(r"\s", "", p)) for p in paras]
            mean = sum(lens) / len(lens)
            if mean > 0:
                std = (sum((l - mean) ** 2 for l in lens) / len(lens)) ** 0.5
                cv = std / mean
                if cv < 0.3:
                    hits.append({
                        "kind": "结构",
                        "id": sid,
                        "matched": f"段落长度变异系数 {cv:.2f}（<0.3，过于均匀）",
                        "count": 1,
                        "why": s.get("why", ""),
                        "suggest": s.get("suggest", ""),
                        "level": s.get("level", "P2"),
                    })
        elif sid == "ending-sublime":
            last = paras[-1] if paras else ""
            if last and re.search(r"愿|让我们|相信|未来|希望|相信.{0,6}(会|能)", last):
                hits.append({
                    "kind": "结构",
                    "id": sid,
                    "matched": "结尾段疑似升华讲道理",
                    "count": 1,
                    "why": s.get("why", ""),
                    "suggest": s.get("suggest", ""),
                    "level": s.get("level", "P2"),
                })
        elif sid == "uniform-sentences":
            # 正文句子数 ≥8 且句长变异系数 <0.25 时提示（GPT 爱把整句卡在 25-45 字）
            if len(sentences) >= 8:
                lens = [len(re.sub(r"\s", "", s0)) for s0 in sentences]
                mean = sum(lens) / len(lens)
                if mean > 0:
                    std = (sum((l - mean) ** 2 for l in lens) / len(lens)) ** 0.5
                    cv = std / mean
                    if cv < 0.25:
                        hits.append({
                            "kind": "结构",
                            "id": sid,
                            "matched": f"句长变异系数 {cv:.2f}（句子数 {len(sentences)}，<0.25，句长过于均匀）",
                            "count": 1,
                            "why": s.get("why", ""),
                            "suggest": s.get("suggest", ""),
                            "level": s.get("level", "P2"),
                        })
        elif sid == "quote-absence":
            # 正文 ≥600 字（去空白）且直引号零出现：人类语料 8.7 处/千词 vs AI 0
            if clean_len >= 600 and not re.search(r"[「」『』“”]", body_text):
                hits.append({
                    "kind": "结构",
                    "id": sid,
                    "matched": f"全文 {clean_len} 字零直引语（「」『』“” 均未出现）",
                    "count": 1,
                    "why": s.get("why", ""),
                    "suggest": s.get("suggest", ""),
                    "level": s.get("level", "P2"),
                })
        elif sid == "long-sentence-absence":
            # 正文句子数 ≥12 且最长句 ≤40 字：人类长句密度是 AI 的 11 倍
            if len(sentences) >= 12:
                max_len = max(len(re.sub(r"\s", "", s0)) for s0 in sentences)
                if max_len <= 40:
                    hits.append({
                        "kind": "结构",
                        "id": sid,
                        "matched": f"句子数 {len(sentences)}，最长句仅 {max_len} 字（≤40，全篇无长句）",
                        "count": 1,
                        "why": s.get("why", ""),
                        "suggest": s.get("suggest", ""),
                        "level": s.get("level", "P2"),
                    })
        elif sid == "punct-monotony":
            # 正文 ≥800 字（去空白）且标点种类 ≤4：新模型标点多样性枯竭
            if clean_len >= 800:
                puncts = [c for c in set(body_text) if c in "，。、；：？！—…「」『』“”（）"]
                if len(puncts) <= 4:
                    found = "".join(sorted(puncts))
                    hits.append({
                        "kind": "结构",
                        "id": sid,
                        "matched": f"全文 {clean_len} 字仅用 {len(puncts)} 种标点（{found}）",
                        "count": 1,
                        "why": s.get("why", ""),
                        "suggest": s.get("suggest", ""),
                        "level": s.get("level", "P2"),
                    })
    return hits


def _default_rules_path() -> Path:
    """定位默认规则库：优先 skill 标准结构（../references/rules.yaml），
    回落到平铺结构（同目录 rules.yaml，即项目内 checks/check_prose 的用法）。"""
    here = Path(__file__).resolve().parent
    skill_ref = here.parent / "references" / "rules.yaml"
    if skill_ref.is_file():
        return skill_ref
    return here / "rules.yaml"


def _default_semantic_rules_path() -> Path:
    """第 2 层语义规则库：../references/semantic-rules.yaml（不存在则返回该路径，调用方自行容错）。"""
    here = Path(__file__).resolve().parent
    return here.parent / "references" / "semantic-rules.yaml"


def check_semantic_candidates(text: str, srules: dict) -> list[dict]:
    """第 2 层预筛：按 semantic-rules.yaml 的 candidate_filter 松正则抓候选句。

    只产出「送审名单」，不产出结论——判对判错由宿主 agent 按 rubric 判卷
    （协议见 SKILL.md「语义层」节）。误杀无妨，漏筛才有害。
    """
    results = []
    if not srules:
        return results
    # 去掉代码块和标题行再切句
    body = re.sub(r"```.*?```", "", text, flags=re.S)
    lines = [ln for ln in body.split("\n") if not ln.strip().startswith("#")]
    body = "\n".join(lines)
    sentences = [s.strip() for s in re.split(r"[。！？?!；\n]", body) if s.strip()]

    for r in srules.get("rules", []):
        cf = r.get("candidate_filter", {})
        pat = cf.get("pattern", "")
        if not pat:
            continue
        lo, hi = cf.get("length_range", [0, 999])
        exclude_digits = bool(cf.get("exclude_digits", False))
        cands = []
        for s in sentences:
            clean = re.sub(r"\s", "", s)
            if not (lo <= len(clean) <= hi):
                continue
            if exclude_digits and re.search(r"\d", s):
                continue
            try:
                m = re.search(pat, s)
            except re.error:
                continue
            if m:
                cands.append({"sentence": s, "match": m.group(0)})
        if cands:
            results.append({
                "kind": "语义候选",
                "rule_id": r.get("id", ""),
                "name": r.get("name", ""),
                "level": r.get("level", "P2"),
                "why": r.get("why", ""),
                "suggest": r.get("suggest", ""),
                "rubric": r.get("rubric", {}),
                "examples": r.get("examples", {}),
                "candidates": cands,
            })
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="AI 味检查")
    parser.add_argument("draft", help="草稿文件路径")
    parser.add_argument("--rules", default="", help="规则库路径，缺省用本目录 rules.yaml")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--semantic", action="store_true",
                        help="附加第2层：语义候选句预筛（判卷由宿主 agent 按 rubric 执行）")
    parser.add_argument("--semantic-rules", default="",
                        help="语义规则库路径，缺省用 ../references/semantic-rules.yaml")
    args = parser.parse_args()

    draft = Path(args.draft)
    if not draft.exists():
        print(f"草稿不存在：{draft}", file=sys.stderr)
        sys.exit(-1)

    rules_path = Path(args.rules) if args.rules else _default_rules_path()
    rules = load_rules(rules_path)

    text = draft.read_text(encoding="utf-8")

    hits = []
    hits += check_patterns(text, rules)
    hits += check_keywords(text, rules)
    hits += check_structural(text, rules)

    semantic_cands = []
    if args.semantic:
        srules_path = (Path(args.semantic_rules) if args.semantic_rules
                       else _default_semantic_rules_path())
        srules = load_rules(srules_path)
        semantic_cands = check_semantic_candidates(text, srules)

    # 按级别排序
    hits.sort(key=lambda h: LEVEL_RANK.get(h.get("level", "P2"), 9))

    if args.json:
        out = {"hits": hits, "total": len(hits)}
        if args.semantic:
            out["semantic_candidates"] = semantic_cands
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        if not hits and not semantic_cands:
            print("✅ 未发现明显 AI 味")
        else:
            if hits:
                print(f"⚠️ 发现 {len(hits)} 类 AI 味特征，建议人工过一遍：\n")
                for h in hits:
                    lvl = h.get("level", "P2")
                    print(f"  [{lvl}] {h['kind']} · {h['id']}  (×{h['count']})")
                    print(f"      命中：{h['matched']}")
                    print(f"      为什么：{h['why']}")
                    if h.get("suggest"):
                        print(f"      怎么改：{h['suggest']}")
                    print()
            if semantic_cands:
                print(f"🔍 语义层候选 {len(semantic_cands)} 组（松正则预筛，须按 rubric 判卷后才能定论）：\n")
                for r in semantic_cands:
                    print(f"  [{r['level']}] {r['rule_id']} · {r['name']}  ({len(r['candidates'])} 句待判)")
                    for c in r["candidates"]:
                        print(f"      候选：{c['sentence']}")
                    print(f"      判卷标准与例句：references/semantic-rules.yaml")
                    print()

    # P0/P1 才算「需处理」，P2 只是提示
    need_fix = any(LEVEL_RANK.get(h.get("level", "P2"), 9) <= 1 for h in hits)
    sys.exit(1 if need_fix else 0)


if __name__ == "__main__":
    main()
