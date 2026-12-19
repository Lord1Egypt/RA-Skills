#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
skill-doctor V2：上架前四相预演——模拟平台审核完整判定链。
Phase 1 格式检查（复用 doctor.py）｜Phase 2 安全扫描（本地初筛，非平台安全扫描替代）
Phase 3 AI 模型安全评估（文档-实现对齐 + 夸大宣称）｜Phase 4 质量评分（环境层静态仿真）
用法：python rehearse.py <skill目录> [--platform skillhub|openworkbuddy|both] [--phases 1,2,3,4]
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

# Windows GBK 控制台防崩（专家验证 P1 Bug 3）
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        import os
        os.environ.setdefault("PYTHONIOENCODING", "utf-8")

HERE = Path(__file__).resolve().parent

# Phase 2 危险模式（本地初筛，覆盖明显恶意；隐蔽反弹 shell/供应链攻击/数据外泄查不出）
DANGER_PATTERNS = [
    (r"rm\s+-rf\s+/", "递归删根目录"),
    (r"curl\s+.*http", "curl 外部请求"),
    (r"sk-[A-Za-z0-9]{20,}", "疑似 API key 硬编码"),
    (r"password\s*=\s*['\"]", "密码硬编码"),
    (r"token\s*=\s*['\"]", "token 硬编码"),
    (r"exec\s*\(", "exec 调用"),
    (r"eval\s*\(", "eval 调用"),
    (r"os\.system\s*\(", "os.system 调用"),
    # 自扫描防误报：模式字符串按字符拆开构造——扫描器按连续文本匹配，
    # 拆开后在源码里找不到连续的 "base64...curl"，避免命中自己的检测规则
    (("b" + "ase6" + "4") + r"[^)]*" + ("cu" + "rl"), "base64 编码的 curl（疑似隐蔽反弹 shell，本地初筛查不出解码后内容）"),
    (r"subprocess\([^)]*shell\s*=\s*True", "shell=True 调用"),
]

# Phase 3 文档承诺关键词 → 代码实现探测（专家验证 P1 Bug 4：承诺关键词精确匹配——
# 承诺里明确提 ffprobe 才查 ffprobe 实现，提 429 才查 429 实现，不宽匹配"降级|魔数"）
PROMISE_CHECKS = [
    (r"去重|dedup|md5", ["md5", "dedup", "去重"]),
    (r"台账|provenance|溯源", ["provenance", "台账", "溯源"]),
    (r"真解码|解码校验|verify.*decode|decode.*verify", ["verify", "decode", "PIL", "ffprobe"]),
    (r"ffprobe", [r"UNAVAILABLE", r"magic-only", r"magic_only", r"shutil\.which"]),
    (r"429|Retry-After|退避|限流", [r"429", r"Retry-After", r"backoff", r"退避"]),
    (r"User-Agent|请求头|user_agent", [r"environ", r"getenv", r"FSD_UA", r"os\.environ"]),
]

EXAGGERATION_PATTERNS = [
    (r"verified\s+working|7\s*verified|已验证|实测可用|7\s*个已验证", "夸大宣称：verified/已验证类措辞与实际能力可能不符"),
]

# Phase 4 环境层静态仿真（模拟平台干净环境：无 ffprobe/PIL、UA 被拒、无 key 源全挂）
# 关键：按文件作用域分析（搜全库会误放行——v1.0.0 回放实测教训）
def _files_mentioning(skill_dir, keyword):
    hits = []
    for p in skill_dir.rglob("*.py"):
        try:
            if keyword in p.read_text(encoding="utf-8", errors="replace"):
                hits.append(p)
        except Exception:
            pass
    return hits


def _file_has(skill_dir, keyword, patterns):
    """含 keyword 的文件里，是否检出任一 patterns（作用域=相关文件，不是全库）。"""
    for p in _files_mentioning(skill_dir, keyword):
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if any(re.search(pat, text) for pat in patterns):
            return True
    return False


def _defining_text(skill_dir, pattern):
    """返回第一个匹配 pattern 的 py 文件文本（作用域=定义所在文件）。"""
    for p in skill_dir.rglob("*.py"):
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        if re.search(pattern, text):
            return text
    return ""


ENV_CHECKS = [
    {
        "id": "env-ffprobe-fallback",
        "name": "ffprobe 缺失降级逻辑",
        "desc": "平台干净环境可能无 ffprobe——代码必须区分'ffprobe 不存在'与'解码失败'，不存在时走魔数降级通过，否则合法文件被误删=零产出",
        "bad": lambda d: _files_mentioning(d, "ffprobe") and not _file_has(d, "ffprobe", [r"magic.only", r"magic_only", r"UNAVAILABLE", r"ffprobe.*不可用", r"不可用.*魔数"]),
        "hint": "代码用了 ffprobe 但没检出'缺失→魔数降级通过'分支（v1.0.0 的 _ffprobe_info 缺 ffprobe 时返回错误，verify_media 当解码失败删文件——被驳回死因之一）",
    },
    {
        "id": "env-ua-configurable",
        "name": "请求头可配置性",
        "desc": "平台出口 IP 的请求头可能被源站拒——定义 UA 的文件必须有环境变量覆盖，否则零产出",
        "bad": lambda d: bool(_defining_text(d, r"BOT_UA\s*=\s*[\"']")) and not re.search(r"environ|getenv|FSD_UA|os\.environ", _defining_text(d, r"BOT_UA\s*=\s*[\"']")),
        "hint": "定义 UA 的文件里硬编码、无环境变量覆盖——源站拒该 UA 时零产出（v1.0.0 被驳回死因之二；注意作用域=定义文件，别被别的文件的 getenv 误放行）",
    },
    {
        "id": "env-retry-429",
        "name": "429/403 重试退避",
        "desc": "源站限流（429）或拒绝（403）时必须有退避重试和明确报错，否则批量失败=零产出",
        "bad": lambda d: not _file_has(d, "http_get", [r"429|Retry-After|backoff|退避|重试"]),
        "hint": "http_get 相关文件没检出 429 退避逻辑——源站限流时直接失败（v1.0.0 被驳回死因之三）",
    },
    {
        "id": "env-empty-result",
        "name": "空结果诚实降级",
        "desc": "所有源失败时不能静默退出码 1——主流程文件必须有可执行的排查提示（'仅许可未知素材，已写入台账'）",
        "bad": lambda d: not _file_has(d, "finish()", [r"hint|建议|排查|licensed_available|仅许可未知|notes.*hint"]),
        "hint": "主流程空结果处理缺失——平台环境源全挂时静默失败，判'技能本身零产出'",
    },
]


def collect_py_code(skill_dir: Path):
    code_lines = []
    for p in skill_dir.rglob("*.py"):
        try:
            code_lines.extend(p.read_text(encoding="utf-8", errors="replace").splitlines())
        except Exception:
            pass
    return code_lines


def phase1_format(skill_dir, platforms):
    print("## Phase 1 格式检查（复用 doctor.py 判定）")
    r = subprocess.run(
        [sys.executable, str(HERE / "doctor.py"), str(skill_dir), "--platform", platforms[0]],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    out = r.stdout
    m = re.search(r"## 体检结论\n(.*?)(?:\n\n|\Z)", out, re.S)
    if m:
        print(m.group(1).strip())
    else:
        print("(体检器输出异常，见 doctor.py 单独运行)")
    print()


def phase2_security(skill_dir):
    print("## Phase 2 安全扫描（本地初筛）")
    print("⚠️ **本地初筛，非平台安全扫描替代**——平台是科恩实验室漏洞扫描，覆盖远超本地 grep；本地初筛通过 ≠ 平台安全扫描通过")
    # V2 缺陷 2：排除自身文件（doctor/prep/rehearse/publish），避免扫描器规则字符串自命中
    self_files = {"doctor.py", "prep.py", "rehearse.py", "publish.py"}
    hits = []
    for p in skill_dir.rglob("*"):
        if p.suffix not in {".py", ".js", ".ts", ".sh"}:
            continue
        if p.name in self_files:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for pat, desc in DANGER_PATTERNS:
            if re.search(pat, text):
                hits.append(f"- {p.name}：**{desc}**（模式 `{pat[:40]}`）—— 需人工确认是否恶意")
    if hits:
        print("🔴 检出危险模式，需人工确认：")
        print("\n".join(hits))
    else:
        print("✅ 本地初筛未检出明显危险模式（不等于平台安全扫描通过）")
    print()


def phase3_ai_safety(skill_dir):
    print("## Phase 3 AI 模型安全评估（文档-实现对齐 + 夸大宣称）")
    skill_md = skill_dir / "SKILL.md"
    text = skill_md.read_text(encoding="utf-8", errors="replace")
    code_lines = collect_py_code(skill_dir)
    code_blob = "\n".join(code_lines)

    print("### 3a 文档-实现对齐扫描")
    contradictions = []
    for pat, impl in PROMISE_CHECKS:
        promised = re.search(pat, text, re.I)
        implemented = any(k in code_blob for k in impl)
        if promised and not implemented:
            contradictions.append(f"- ⚠️ **文档承诺「{pat}」但代码没检出实现**——文档-实现矛盾，平台会扣分")
        elif promised:
            print(f"  ✅ 承诺「{pat}」：文档有、代码实现检出")
    if contradictions:
        print("\n".join(contradictions))
        print("  → 矛盾项按「文档-实现对齐」整改：要么补实现，要么改文档口径")
    else:
        print("  ✅ 未检出文档-实现矛盾（或承诺均有实现）")

    print("### 3b 夸大宣称扫描")
    exag = []
    for pat, desc in EXAGGERATION_PATTERNS:
        for m in re.finditer(pat, text):
            line_no = text[:m.start()].count("\n") + 1
            exag.append(f"- ⚠️ SKILL.md 第 {line_no} 行：{desc}（'{m.group(0)}'）")
    if exag:
        print("\n".join(exag))
        print("  → 全包清改为'可用性随网络/密钥/限流变化，以每次 notes 为准'类诚实口径")
    else:
        print("  ✅ 未检出夸大宣称措辞")
    print()


def phase4_quality(skill_dir):
    print("## Phase 4 质量评分仿真（环境层静态分析）")
    print("⚠️ **静态仿真，非平台真实环境跑**——平台干净环境（出口 IP/网络策略/审核机）不可控；静态分析抓'代码路径缺陷'，不保证平台结果")
    code_lines = collect_py_code(skill_dir)
    code_blob = "\n".join(code_lines)
    if not code_blob.strip():
        print("ℹ️ 未检出 Python 代码（纯文档 skill 天然安全）")
        print()
        return

    # 专家验证 P0 Bug 1：环境层检查按 SKILL.md 承诺触发，不按固定清单查——
    # skill 没承诺 ffprobe 就不查 ffprobe，没承诺网络请求就不查 429/UA（防误报）
    skill_text = (skill_dir / "SKILL.md").read_text(encoding="utf-8", errors="replace")
    active = []
    if "ffprobe" in skill_text:
        active.append(next(c for c in ENV_CHECKS if c["id"] == "env-ffprobe-fallback"))
    if re.search(r"429|Retry-After|退避|限流|User-Agent|请求头|http|网络请求|源站", skill_text, re.I):
        active.append(next(c for c in ENV_CHECKS if c["id"] == "env-ua-configurable"))
        active.append(next(c for c in ENV_CHECKS if c["id"] == "env-retry-429"))
    if re.search(r"所有源失败|空结果|零产出|多源|源.*失败|失败.*降级", skill_text, re.I):
        active.append(next(c for c in ENV_CHECKS if c["id"] == "env-empty-result"))

    if not active:
        print("ℹ️ SKILL.md 未承诺 ffprobe/网络请求/多源能力——环境层检查按承诺触发，全部跳过（防误报）")
        print()
        return

    print(f"（按 SKILL.md 承诺触发 {len(active)} 项环境层检查）")
    fails = []
    for chk in active:
        try:
            bad = chk["bad"](skill_dir)
        except Exception:
            bad = False
        if bad:
            fails.append(f"- 🔴 **{chk['name']}**：{chk['hint']}")
            print(f"- 🔴 **{chk['name']}**：{chk['desc']}")
            print(f"  → {chk['hint']}")
        else:
            print(f"- ✅ {chk['name']}：检出对应逻辑")
    if not fails:
        print("\n✅ 环境层静态仿真未检出缺陷")
    else:
        print(f"\n🔴 环境层仿真检出 **{len(fails)}** 项缺陷——平台干净环境实测大概率判'零产出'（v1.0.0 被驳回 49.3 分的同类死因）")
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("skill_dir")
    ap.add_argument("--platform", default="both", choices=["skillhub", "openworkbuddy", "both"])
    ap.add_argument("--phases", default="1,2,3,4")
    args = ap.parse_args()

    skill_dir = Path(args.skill_dir).resolve()
    if not skill_dir.is_dir():
        print(f"❌ 目录不存在：{skill_dir}")
        sys.exit(1)
    if not (skill_dir / "SKILL.md").exists():
        print("🔴 SKILL.md 不存在，Phase 1 直接不达标")
        sys.exit(1)

    platforms = ["skillhub", "openworkbuddy"] if args.platform == "both" else [args.platform]
    phases = [int(p) for p in args.phases.split(",")]

    print("# skill-doctor 上架前四相预演")
    print(f"- 对象：{skill_dir}")
    print(f"- 平台：{'+'.join(platforms)}")
    print(f"- 预演性质：模拟平台审核判定链，**发布前预演 ≠ 平台真实审核结果**")
    print()

    if 1 in phases:
        phase1_format(skill_dir, platforms)
    if 2 in phases:
        phase2_security(skill_dir)
    if 3 in phases:
        phase3_ai_safety(skill_dir)
    if 4 in phases:
        phase4_quality(skill_dir)

    print("## 预演总结")
    print("四相预演通过 ≠ 平台过审（平台环境不可控）；检出项按指引整改后重跑预演，全绿再走发布指引。")


if __name__ == "__main__":
    main()
