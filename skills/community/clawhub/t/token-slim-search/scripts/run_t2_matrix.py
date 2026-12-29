#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""P-112 T2-DEV 研发岗：6 例真样张真跑 → results/matrix_metrics.json 唯一真值源。"""
from __future__ import annotations
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import token_slim_search as S

W = Path("/Users/davyli/WorkBuddy/2026-12-04-20-22-02/省Token搜索_方法验证_20261227")
E, SMP = W / "results", W / "results/samples"
SMP.mkdir(parents=True, exist_ok=True)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def rows_from_sh(limit=18):
    d = json.loads((E / "证据_SHCH真搜汇总_P112.json").read_text(encoding="utf-8"))
    out = []
    for slug, v in list(d["sh_relevant"].items())[:limit]:
        out.append({"title": v["name"] or slug, "url": "https://api.skillhub.cn/api/v1/skills/" + slug,
                    "snippet": v["desc"], "source": "skillhub-search"})
    return out


def rows_from_ch(limit=18):
    d = json.loads((E / "证据_SHCH真搜汇总_P112.json").read_text(encoding="utf-8"))
    out = []
    for slug, v in list(d["ch_relevant"].items())[:limit]:
        out.append({"title": v["name"] or slug, "url": "https://clawhub.ai/" + slug,
                    "snippet": v["desc"], "source": "clawhub-search"})
    return out


def rows_from_sh_primary(limit=10):
    d = json.loads((E / "证据_SH一手SKILLMD_P112.json").read_text(encoding="utf-8"))
    out = []
    for slug, v in list(d.items())[:limit]:
        first = " ".join(l.strip() for l in v["text"].splitlines() if l.strip() and not l.startswith(("---", "#")))[:260]
        out.append({"title": "SkillHub 一手 SKILL.md｜" + slug,
                    "url": "https://api.skillhub.cn/api/v1/skills/" + slug + "/file?path=SKILL.md",
                    "snippet": first, "source": "skillhub-primary"})
    return out


def rows_from_ch_primary(limit=10):
    d = json.loads((E / "证据_CH一手inspect_P112.json").read_text(encoding="utf-8"))
    out = []
    for slug, v in list(d.items())[:limit]:
        out.append({"title": "ClawHub 一手 inspect｜" + slug,
                    "url": "https://clawhub.ai/" + slug,
                    "snippet": (v.get("summary") or v.get("description") or "")[:260],
                    "source": "clawhub-primary"})
    return out


def write_sample(name: str, rows: list[dict], query: str) -> Path:
    ext = Path(name).suffix.lower()
    p = SMP / name
    if ext == ".json":
        p.write_text(json.dumps({"query": query, "results": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif ext == ".jsonl":
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    elif ext == ".html":
        links = "\n".join(f'  <li><a href="{r["url"]}">{r["title"]} - {r["snippet"]}</a></li>' for r in rows)
        p.write_text("<!doctype html><html><head><title>本地搜索结果页副本</title></head>"
                     "<body><ul>\n" + links + "\n</ul></body></html>\n", encoding="utf-8")
    else:
        p.write_text("\n".join(f'{r["title"]} | {r["url"]} | {r["snippet"]}' for r in rows) + "\n", encoding="utf-8")
    return p


def saving(before: int, after: int) -> float:
    return 0.0 if before <= 0 else round(100.0 * (before - after) / before, 2)


def run_case(cid, grade, role, scene, form, path, source, query, sha, top=8, cap=180, allow=(), block=()):
    raw = S.convert(path)
    baseline_rows = raw
    baseline_text = S.render(baseline_rows)
    t0 = S.text_tokens(baseline_text)

    full = S.filter_rows(baseline_rows, query, top, cap, 1, set(allow), set(block))
    q = S.quality_metrics(baseline_rows, full["output_rows"], query)
    verdict = "PASS"
    fallback = q["fallback_reason"]
    if fallback:
        verdict = "CONSERVATIVE_PASSTHROUGH"
    t_full = t0 if fallback else S.text_tokens(S.render(full["output_rows"]))

    filt = S.filter_rows(baseline_rows, query, 9999, 9999, 0, set(), set())
    clip = S.filter_rows(baseline_rows, query, 9999, cap, 0, set(), set())
    cache = S.multi_turn_cache(baseline_rows, set())
    t_repeat = S.text_tokens(S.render(baseline_rows))
    t_cache = S.text_tokens(S.render(cache["new_rows"]))
    rules = S.distill_rules(query, top, cap, 1, list(allow), list(block))
    replay = S.replay_distilled(baseline_rows, rules)
    replay_tokens = t_full if fallback else replay["report"]["text_tokens_after"]

    all_relevant = not any(d.get("reason") == "low_relevance" and S.overlap(
        d.get("title", "") + " " + d.get("snippet", ""), S.terms(query)) >= 1 for d in full["dropped"])
    cred = any(k in baseline_text.lower() for k in ("skh_", "api_key=", "bearer ", "private_key"))

    return {
        "id": cid, "grade": grade, "role": role, "scene": scene, "form": form,
        "path": str(path), "source": source, "source_sha256": sha, "query": query,
        "verdict": verdict,
        "bytes_before": path.stat().st_size,
        "bytes_after": len(S.render(full["output_rows"]).encode("utf-8")),
        "tokens_before": t0, "tokens_after": t_full, "saving_pct": saving(t0, t_full),
        "retention_pct": 0.0 if not q["applicable"] else q["retention_pct"],
        "missing_numbers": q["missing_numbers"], "missing_urls": q["missing_urls"],
        "struct_errors": q["struct_errors"], "fallback_reason": fallback,
        "all_relevant": all_relevant, "credential_passthrough": cred,
        "actions": {
            "filter_only": {"tokens_before": t0, "tokens_after": S.text_tokens(S.render(filt["output_rows"])),
                            "saving_pct": saving(t0, S.text_tokens(S.render(filt["output_rows"]))),
                            "kept": filt["report"]["kept_count"], "dropped": filt["report"]["dropped_count"]},
            "clip_only": {"tokens_before": t0, "tokens_after": S.text_tokens(S.render(clip["output_rows"])),
                          "saving_pct": saving(t0, S.text_tokens(S.render(clip["output_rows"]))),
                          "cap_chars": cap},
            "full_four_stage": {"tokens_before": t0, "tokens_after": t_full,
                                "saving_pct": saving(t0, t_full),
                                "kept": full["report"]["kept_count"], "dropped": full["report"]["dropped_count"],
                                "rules": {"top": top, "snippet_chars": cap, "min_overlap": 1,
                                          "allow": list(allow), "block": list(block)}},
            "multi_turn_cache": {"rounds": 2, "duplicated": cache["duplicated"],
                                 "second_round_tokens_before": t_repeat, "second_round_tokens_after": t_cache,
                                 "saving_pct": saving(t_repeat, t_cache),
                                 "note": "对照第二轮原样重复发送未去重结果；无重复条目时诚实为0"},
            "distill_replay": {"rule_sha256": rules["rule_sha256"],
                               "tokens_after": replay_tokens, "same_as_full": replay_tokens == t_full,
                               "applicable": "高频重复＋输入输出结构化＋本地过保真闸三条齐；首次投入后本地复跑零云端调用，直通裁定同源继承"},
        },
    }


def main():
    sh_rows = rows_from_sh(20)
    ch_rows = rows_from_ch(40)
    sh_pri = rows_from_sh_primary(12)
    ch_pri = rows_from_ch_primary(12)

    specs = [
        ("A1_rep", "A", "代表", "改结果上下文", "json", "A1_search_results.json", sh_rows,
         "token 上下文 压缩", (), ("spam.com",)),
        ("A2_rep", "A", "代表", "改结果上下文", "jsonl", "A2_primary_results.jsonl", sh_pri,
         "上下文 压缩 保留", (), ()),
        ("A3_rep", "A", "代表", "生结果卡", "html", "A3_serp_local.html", sh_rows[:14],
         "搜索 去重 token", (), ()),
        ("A4_stress", "A", "压力", "识相关性与保真", "txt", "A4_mixed_results.txt",
         ch_rows + ch_rows[:4], "搜索", (), ()),
        ("B1_rep", "B", "代表", "识相关性与保真", "json", "B1_public_primary.json", sh_pri[:10],
         "count_tokens token", (), ()),
        ("B2_stress", "B", "压力", "改结果上下文", "jsonl", "B2_public_inspect.jsonl", ch_pri[:10],
         "token compression context", (), ()),
    ]
    cases = []
    for cid, grade, role, scene, form, fname, rows, query, allow, block in specs:
        p = write_sample(fname, rows, query)
        src = ("A 级本机真语料（源自 T1 平台真搜回包／一手原文，原文件只读，sha256 入账）"
               if grade == "A" else
               "B 级公开真源（源自 T1 平台公开一手 SKILL.md／inspect 回包，出处 URL 与 blob_sha 入账）")
        cases.append(run_case(cid, grade, role, scene, form, p, src, query, sha(p.read_bytes()),
                              top=8, cap=180, allow=allow, block=block))

    valid = [c for c in cases if c["verdict"] == "PASS"]
    passthrough = [c for c in cases if c["verdict"] == "CONSERVATIVE_PASSTHROUGH"]
    avg_save = round(sum(c["saving_pct"] for c in valid) / len(valid), 2) if valid else 0.0
    app = [c for c in valid if c["retention_pct"] > 0]
    avg_ret = round(sum(c["retention_pct"] for c in app) / len(app), 2) if app else 0.0
    all_ret = round(sum(c["retention_pct"] for c in valid) / len(valid), 2) if valid else 0.0

    scene_totals = {}
    for c in valid:
        a = c["actions"]
        for key in ("filter_only", "clip_only", "full_four_stage", "multi_turn_cache"):
            scene_totals.setdefault(key, []).append(a[key]["saving_pct"])
    scene_totals = {k: round(sum(v) / len(v), 2) for k, v in scene_totals.items()}
    absorption_acceptance = [
        {"id": "F6-1", "name": "逐条保真保留校验", "accept": "适用例关键数字/URL 保留 100%、结构错 0、不过直通原件"},
        {"id": "F6-2", "name": "四层计量与多路由真计数", "accept": "tiktoken cl100k_base 真计数逐例可复算，platform_invoice=not_measured"},
        {"id": "F6-3", "name": "逐条剔除原因报告", "accept": "输入条数=保留+剔除、每条原因非空"},
        {"id": "F6-4", "name": "本地 HTML 只读结果卡解析", "accept": "零外联、零脚本、结构错 0"},
    ]

    d = {
        "step": "P-112 T2", "date": "2026-12-27", "material_family": "search",
        "tokenizer": "tiktoken cl100k_base", "evidence_grade": "A 级本机真语料 4／B 级公开真源 2",
        "cases_total": len(cases), "valid_total": len(valid),
        "forms": ["json", "jsonl", "html", "txt"],
        "avg_saving_pct": avg_save, "avg_retention_pct": avg_ret,
        "all_cases_retention_pct": all_ret,
        "total_struct_errors": sum(c["struct_errors"] for c in valid),
        "total_whitelist_misses": sum(len(c["missing_urls"]) for c in valid),
        "conservative_passthrough": len(passthrough),
        "all_relevant": all(c["all_relevant"] for c in cases),
        "credential_passthrough": any(c["credential_passthrough"] for c in cases),
        "positioning": "已搜到的搜索/爬虫/RAG 结果贴给 AI 前的上下文瘦身；不联网、不抓新网页",
        "metric_layers": {
            "formula_exact": "字符/4 粗估仅作参考，不进主指标；主指标为 tiktoken cl100k_base 真计数确定性复算",
            "text_token_exact": "统一结果卡输入 vs 四段瘦身后送模型文本，按 tiktoken cl100k_base 逐例真计数；分层动作各标适用场景",
            "platform_invoice": "not_measured（本轮未调云端文本/搜索 API，禁把本地真计数冒充平台真实账单）",
            "format_byte_saving": "仅传输/存储字节，不换算成 token",
        },
        "scene_totals": scene_totals,
        "absorption_acceptance": absorption_acceptance,
        "cases": cases,
    }
    (E / "matrix_metrics.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("cases", len(cases), "valid", len(valid), "passthrough", len(passthrough),
          "avg_save", avg_save, "avg_ret", avg_ret, "struct_err", d["total_struct_errors"])
    for c in cases:
        print(" ", c["id"], c["verdict"], "save", c["saving_pct"], "ret", c["retention_pct"],
              "miss_num", len(c["missing_numbers"]), "miss_url", len(c["missing_urls"]),
              "fallback", c["fallback_reason"][:60])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
