# -*- coding: utf-8 -*-
"""make_llms — 仓库 llms.txt 生成器（v6.6.0，可发现性纵深）。

面向 agent 检索的仓库说明书（llmstxt.org 规约）：标题/摘要/核心入口/
关键文档指引。输出到仓库根 llms.txt（随仓分发）；发布包不含（仓库资产
非技能资产）。源=cli_manifest.json 与 SKILL 头部——单一来源派生，不手写
第二份。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def main():
    cm = json.load(open(os.path.join(HERE, "cli_manifest.json"), encoding="utf-8"))
    sk = open(os.path.join(ROOT, "SKILL.md"), encoding="utf-8").read()
    head = [ln for ln in sk.split("\n") if ln.startswith("# ") or ln.startswith("> ")]
    out = ["# paper-rewriter", ""]
    out += [ln.lstrip("> ") for ln in head[:3]]
    out.append("")
    out.append("## Scripts")
    out.append("")
    for name, d in cm.get("scripts", {}).items():
        out.append("- `%s`（scripts/%s）: %s"
                   % (name[:-3] if name.endswith(".py") else name, name,
                      d.get("role", "")))
    out.append("")
    out.append("## Key docs")
    out.append("")
    for rel, desc in (("SKILL.md", "入口主文档（触发词/路由/调用协议）"),
                      ("references/INDEX.md", "任务→文档路由"),
                      ("references/calibration.md", "阈值校准证据"),
                      ("references/feature_status.md", "逐代际能力清单"),
                      ("references/honest_boundaries.md", "诚实边界（先读）")):
        out.append("- [%s](%s): %s" % (rel, rel, desc))
    out.append("")
    out.append("## Verification")
    out.append("")
    out.append("- `python scripts/selfcheck.py` — 包内自检（环境/结构/冒烟/对账）")
    out.append("- `python scripts/goldset_check.py` — 行为回归基准对账")
    out.append("- `python scripts/calibrate.py` — 阈值校准证据")
    dst = os.path.join(ROOT, "llms.txt")
    with open(dst, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("llms.txt -> %s（%d 行）" % (dst, len(out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
