#!/usr/bin/env python3
"""kb_classify —— 知识条目分类器（零依赖）

给一段文本/一个 Markdown 文件判定知识类别：
  域 domain:  D 决策 / K 口径 / X 经验 / S 状态 / F 事实
  时效 timeliness 提示:  superseded / stale / valid
  证据 evidence 提示:    pending / mid / strong
  密级 sensitivity 提示: sensitive / internal / public

启发式关键词判定，确定性输出，不调用模型。判定结果是「提示」，
最终类别由人确认后写入卡片（写回闭环）。

用法:
  python3 kb_classify.py --text "我们最终决定用 openid 作租户键…"
  python3 kb_classify.py --file 卡片.md
  echo "内容" | python3 kb_classify.py --stdin
  python3 kb_classify.py --selftest
"""
import argparse
import json
import re
import sys

# 关键词表：命中即加分，取最高分域。顺序即优先级（同分取先出现者）。
DOMAIN_RULES = [
    ("D", ["决定", "选定", "拍板", "改为", "采用", "放弃", "排除", "取舍", "方案是", "决策", "权衡", "选型"]),
    ("K", ["口径", "统一表述", "对外称", "统计口径", "一律按", "表述为", "说法", "规范说法", "对齐"]),
    ("X", ["教训", "踩坑", "根因", "复发", "翻车", "失败", "排查", "问题现象", "修复", "经验", "坑"]),
    ("S", ["当前阶段", "下一步", "卡点", "进行中", "已完成", "在研", "排期", "里程碑", "状态"]),
]
TIMELINESS_RULES = [
    ("superseded", ["已取代", "被替代", "继任", "不再适用", "已废弃", "作废"]),
    ("stale", ["已过期", "过期", "失效", "旧版", "历史", "当时", "曾经"]),
]
EVIDENCE_RULES = [
    ("pending", ["待补证", "待核实", "请核实", "存疑", "推断", "估计", "大概", "应该"]),
    ("strong", ["实测", "文档路径", "任务链接", "见 [[", "来源：", "证据：", "已验证", "复现"]),
]
SENSITIVITY_RULES = [
    ("sensitive", ["密码", "口令", "密钥", "token", "身份证", "体检", "手机号", "隐私", "只记路径"]),
    ("internal", ["内部", "不外传", "仅限团队", "未公开", "保密"] + ["对齐", "内部口径"]),
]


def score(text, rules):
    best, best_score = None, 0
    for label, kws in rules:
        s = sum(text.count(k) for k in kws)
        if s > best_score:
            best, best_score = label, s
    return best, best_score


def classify(text):
    domain, dscore = score(text, DOMAIN_RULES)
    if not domain or dscore == 0:
        domain = "F"  # 默认事实（raw 陈述）
    tim, _ = score(text, TIMELINESS_RULES)
    ev, _ = score(text, EVIDENCE_RULES)
    sen, _ = score(text, SENSITIVITY_RULES)
    return {
        "domain": domain,
        "domain_name": {"D": "决策", "K": "口径", "X": "经验", "S": "状态", "F": "事实"}[domain],
        "timeliness_hint": tim or "valid",
        "evidence_hint": ev or "mid",
        "sensitivity_hint": sen or "public",
        "confidence": "high" if dscore >= 2 else ("low" if dscore == 0 else "mid"),
    }


def selftest():
    cases = [
        ("我们最终决定用 openid 作租户键，放弃了客户端直连方案", "D"),
        ("对外统一口径：在架 8 款，以清单为准", "K"),
        ("教训：发布包里有 .pyc 导致扫描失败，根因是 __pycache__ 没清", "X"),
        ("当前阶段：H5 已完成，下一步做云函数，卡点是类目", "S"),
        ("2026-12-04 会议记录：讨论了检索方案", "F"),
    ]
    ok = True
    for text, want in cases:
        got = classify(text)["domain"]
        flag = "OK" if got == want else "FAIL"
        if got != want:
            ok = False
        print(f"  [{flag}] want={want} got={got} :: {text[:24]}…")
    print("SELFTEST", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="知识条目分类器（域/时效/证据/密级提示）")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--text", help="直接给文本")
    g.add_argument("--file", help="读 Markdown 文件")
    g.add_argument("--stdin", action="store_true", help="从标准输入读")
    ap.add_argument("--selftest", action="store_true", help="跑自测并退出")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    if args.text:
        text = args.text
    elif args.file:
        try:
            with open(args.file, encoding="utf-8") as fh:
                text = fh.read()
        except OSError as exc:
            print(f"KB-C101 读文件失败：{type(exc).__name__}", file=sys.stderr)
            return 1
    elif args.stdin or not sys.stdin.isatty():
        text = sys.stdin.read()
    else:
        ap.print_help()
        return 0

    if not text.strip():
        print("KB-C102 输入为空，未分类", file=sys.stderr)
        return 1
    print(json.dumps(classify(text), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
