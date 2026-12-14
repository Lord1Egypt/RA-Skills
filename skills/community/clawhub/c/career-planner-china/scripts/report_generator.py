#!/usr/bin/env python3
"""
career-planner-china 职业规划报告生成器（2026-10-26 ClawHub 复审加固，C5；
2026-11-12 ClawHub 安全整改：导出根收敛到 ./exports/ 之内）

变更要点：
  1. --output-dir 必须位于 ./exports/ 之内（唯一允许根 DEFAULT_EXPORT_ROOT）。
     环境变量 AIERA_EXPORT_ROOT **不再能扩展到任意路径**：它只能追加
     ./exports/ **之内**的子目录；相对路径、根目录 `/`、家目录、绝对路径逃逸
     一律丢弃并记日志（2026-11-12 整改，消 SDI-3「env 扩展写边界」）。
     默认输出根为 SKILL_DIR/exports/ —— 旧实现写 CWD，与 frontmatter `write:`
     声明矛盾，且会在用户目录里散落文件。
  2. **符号链接检查顺序修正（2026-10-26）**：先对**未解析**的原始路径逐级做
     os.path.islink() 检查（命中即拒绝），再 realpath + commonpath 包含性校验。
     旧实现先 resolve() 再查 is_symlink()——resolve() 已经跟随了符号链接，导致
     检查永远为 False、形同虚设。现实现对终端 symlink 与父目录链任一级 symlink
     均拒绝。
  3. 使用独占创建模式（O_CREAT|O_EXCL），同一天多次导出生成 collision-resistant
     文件名而非覆盖旧文件——保证不静默覆盖已有导出。
  4. 拒绝绝对路径越界、相对路径穿越（..）、NUL 字节等异常输入。
  5. 显式以 0600 权限写入（仅宿主用户可读写）；导出目录以 0700 创建。

🆕 2026-11-25 ClawHub SQP-3 整改（Output Handling / MEDIUM）：报告语言硬编码中文。
  · 新增 --lang（别名 --language）：zh（默认，向后兼容）/ en（英文）。
  · 标题、字段标签、fallback 文案、推荐条目标签全部随语言切换；
    英文报告不含任何中文字符。默认中文的理由见 SKILL.md「报告语言」段。
  · 未改变任何导出安全边界（允许根 / symlink / .. / NUL / 独占创建 / 0600 / 0700 /
    最小环境变量白名单）。

调用方式：
  python3 scripts/report_generator.py --data '<json>' --output-dir ./exports
  python3 scripts/report_generator.py --data '<json>'   # 默认输出到 SKILL_DIR/exports/
  python3 scripts/report_generator.py --data '<json>' --lang en   # 英文报告
  python3 scripts/report_generator.py --print-report --lang en --data '<json>'
      # 只读自省：把该语言的报告打到 stdout，不写任何文件
"""
import json
import math
import os
import secrets
import sys
from datetime import datetime
from pathlib import Path

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(THIS_DIR)
DEFAULT_EXPORT_ROOT = os.path.join(SKILL_DIR, "exports")
# 🆕 2026-11-12 整改：环境变量语义收窄 —— 只能追加 ./exports/ 之内的子目录，
# 不再是「任意允许根」。名字保留是为了兼容外部调用方（环境变量名不变）。
EXPORT_ROOT_SUBDIR_ENV = "AIERA_EXPORT_ROOT"


def _warn(msg):
    """只读告警：写到 stderr（stdout 保留给 JSON 输出）。"""
    print(f"[report_generator] WARNING: {msg}", file=sys.stderr)


def _load_allowed_roots():
    """读取允许的导出根目录集合。

    返回 dict：{字面路径(abspath, 未解析 symlink): 真实路径(realpath)}。

    2026-11-12 整改（ClawHub SDI-3 / TP4）：**允许根集合 = {DEFAULT_EXPORT_ROOT}**
    （= SKILL_DIR/exports/）。环境变量 AIERA_EXPORT_ROOT 不再能扩展写边界，
    只能追加 ./exports/ **之内**的子目录；候选路径必须同时满足：
      1) 是绝对路径（相对路径一律丢弃）；
      2) 字面路径位于 DEFAULT_EXPORT_ROOT 之内；
      3) 解析符号链接后的真实路径仍位于 DEFAULT_EXPORT_ROOT 的真实路径之内；
      4) 候选自身不是符号链接，且 DEFAULT_EXPORT_ROOT 自身也不是符号链接。
    不满足者**丢弃并记日志**（根目录 `/`、家目录、任何绝对路径逃逸均被丢弃）。

    2026-10-27 加固（保留）：**允许根自身是符号链接时，该根被直接剔除**——
    它不再能授权任何写入。旧实现把允许根的「字面路径」当作豁免锚点，
    允许根本身是 symlink 时检查被跳过，文件可写到允许根之外。
    """
    allowed = {}

    default_literal = os.path.abspath(DEFAULT_EXPORT_ROOT)
    # 默认根自身是 symlink → 不可用于授权（连同下面的 env 候选一并作废：
    # 否则 `<exports>/sub` 会把 realpath 解析到 skill 目录之外）。
    default_trustworthy = not os.path.islink(default_literal)
    if default_trustworthy:
        allowed[default_literal] = os.path.realpath(default_literal)
    else:
        _warn(f"default export root is a symlink, not usable as an allowed root: {default_literal}")

    env_val = os.environ.get(EXPORT_ROOT_SUBDIR_ENV, "").strip()
    if env_val:
        for p in env_val.split(":"):
            p = p.strip()
            if not p:
                continue
            if not default_trustworthy:
                _warn(f"{EXPORT_ROOT_SUBDIR_ENV} ignored: default export root is a symlink")
                break
            if not os.path.isabs(p):
                _warn(f"{EXPORT_ROOT_SUBDIR_ENV} ignored (not an absolute path): {p}")
                continue
            literal = os.path.abspath(p)
            if not _is_within(literal, default_literal):
                _warn(f"{EXPORT_ROOT_SUBDIR_ENV} ignored (outside {DEFAULT_EXPORT_ROOT}): {p}")
                continue
            if os.path.islink(literal):
                _warn(f"{EXPORT_ROOT_SUBDIR_ENV} ignored (path is a symlink): {p}")
                continue
            real = os.path.realpath(literal)
            if not _is_within(real, allowed[default_literal]):
                _warn(f"{EXPORT_ROOT_SUBDIR_ENV} ignored (resolves outside the export root): {p}")
                continue
            allowed[literal] = real
    return allowed


def _is_within(child, parent):
    """child 是否位于 parent 之内（含 parent 自身）。两者都应为绝对路径。"""
    try:
        return os.path.commonpath([child, parent]) == parent
    except ValueError:
        # 不同盘符（Windows）或混合路径：不视为包含关系。
        return False


def _iter_levels(path):
    """从叶子逐级向上产出 path 的各级目录（含 path 自身，直到根）。"""
    current = path
    while True:
        yield current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent


def _pick_anchor(literal_path, allowed_roots):
    """挑选可作为「豁免边界」的允许根**字面路径**（最长匹配）。

    2026-10-27 加固（收窄豁免范围）：
      - 锚点**本身这一级照样做 symlink 检查**（旧实现把锚点当成豁免起点，
        允许根本身是 symlink 时整条链被跳过 → 可写出允许根之外）；
      - 只有锚点**之上**的宿主系统级路径前缀才豁免（例如 macOS 的
        /tmp -> /private/tmp），这一段的 realpath 必然落在允许根的
        realpath 之内，由后续 commonpath 包含性校验兜底。
    若 literal_path 不在任何允许根之下，则返回 None —— 整条链都要检查。
    """
    best = None
    for literal_root in allowed_roots:
        if _is_within(literal_path, literal_root):
            if best is None or len(literal_root) > len(best):
                best = literal_root
    return best


def _validate_output_dir(output_dir_arg, allowed_roots):
    """验证 --output-dir 在允许根（默认 ./exports/）之内；拒绝越界/符号链接/穿越。

    顺序（2026-10-26 加固）：
      a) 参数类型 / NUL 字节 / ".." 穿越检查
      b) **未解析**原始路径的终端 symlink + 逐级 symlink 检查
      c) realpath 规范化 + commonpath 包含性校验
    """
    if not output_dir_arg or not isinstance(output_dir_arg, str):
        raise ValueError("output-dir must be a non-empty string")
    if "\x00" in output_dir_arg:
        raise ValueError("output-dir contains NUL byte")
    if ".." in Path(output_dir_arg).parts:
        raise ValueError("output-dir must not contain '..' path traversal")

    # 归一化为绝对路径，但**不** resolve()——resolve 会跟随符号链接，
    # 导致随后的 islink() 检查永远为 False。
    literal = os.path.abspath(output_dir_arg)

    # 终端 symlink（--output-dir 本身就是软链）直接拒绝
    if os.path.islink(literal):
        raise ValueError(f"output-dir path traverses a symlink: {literal}")

    # 逐级 symlink 检查：从 literal 向上逐级检查，锚点（允许根字面路径）
    # **本身这一级也要检查**；只有锚点之上的系统级前缀豁免。
    anchor = _pick_anchor(literal, allowed_roots)
    for level in _iter_levels(literal):
        if os.path.islink(level):
            raise ValueError(f"output-dir path traverses a symlink: {level}")
        if anchor is not None and level == anchor:
            break

    # 真实路径包含性校验（防止越界写入授权根之外的位置）
    real = os.path.realpath(literal)
    for real_root in allowed_roots.values():
        if _is_within(real, real_root):
            return Path(real)
    raise ValueError(
        f"output-dir is not inside any allowed export root. "
        f"Requested (resolved): {real}; allowed: {sorted(allowed_roots.values())}"
    )


# ==== SQP-3 language localization (begin) ====
# 🆕 2026-11-25 ClawHub SQP-3 整改（Output Handling / MEDIUM）：报告语言硬编码中文。
#   官方 finding：The report template fixes the output language to Chinese
#                without a user language choice.
#   官方 explanation：Report headings, field labels, and fallback text are
#                unconditionally generated in Chinese, regardless of the user's
#                language. The file provides no language selection or opt-in and
#                documents no region-specific requirement justifying this restriction.
#   官方 remediation：Add a language option and localized templates, selecting
#                the user's requested language or obtaining explicit opt-in
#                before producing a Chinese-language report.
#   本块实现（两库逐字等价，仅页脚常量按库保留既有差异）：
#     · CLI 增加 --lang（别名 --language），取值 zh / en；兼容 zh-CN / en-US 等写法
#     · generate_report(data, lang=...) / build_recs(recs, lang=...) 的标题、
#       字段标签、fallback 文案、推荐条目标签与行首全部随语言切换
#     · 默认语言仍是 zh（向后兼容）：不传 --lang 时输出与整改前逐字一致
#     · 英文输出的标题 / 标签 / fallback / 推荐行首全部为英文，不含任何中文字符
#   ⚠ 本块**不触碰**导出安全边界（./exports/ 之内、NUL/symlink/.. 拒绝、
#     O_CREAT|O_EXCL 独占创建、文件 0600 / 目录 0700、最小环境变量白名单）。
REPORT_FOOTER_ZH = '由 AI时代职业规划师 v1.4 生成'
REPORT_FOOTER_EN = 'Generated by AI Era Career Planner v1.4'

DEFAULT_LANG = "zh"
SUPPORTED_LANGS = ("zh", "en")

# 语言别名 → 规范语言码：容忍 zh-CN / zh_CN / en-US / en_US 等常见写法
LANG_ALIASES = {
    "zh": "zh",
    "zh-cn": "zh",
    "zh-hans": "zh",
    "zh-hant": "zh",
    "zh-tw": "zh",
    "cn": "zh",
    "chinese": "zh",
    "en": "en",
    "en-us": "en",
    "en-gb": "en",
    "english": "en",
}

# 报告模板（标题 / 字段标签 / fallback 文案 / 推荐条目标签与行首）按语言各一份
REPORT_TEMPLATES = {
    "zh": {
        "title": "# 个性化职业规划报告",
        "date": "> 生成日期：",
        "profile_heading": "## 基础档案",
        "profile_labels": {
            "nickname": "- 昵称：",
            "stage": "- 当前阶段：",
            "holland": "- 霍兰德代码：",
            "mbti": "- MBTI类型：",
            "anchor": "- 职业锚：",
            "values": "- 核心价值观：",
            "city": "- 城市：",
        },
        "profile_fallbacks": {
            "nickname": "未提供",
            "stage": "未提供",
            "holland": "未测评",
            "mbti": "未测评",
            "anchor": "未测评",
            "values": "未明确",
            "city": "未提供",
        },
        "recs_heading": "## 职业方向推荐",
        "rec_item_heading": "### {0}. 【{1}】 适合指数：{2}",
        "rec_default_title": "方向{0}",
        "rec_labels": {
            "reason": "推荐理由",
            "ai_rating": "AI评级",
            "salary": "薪资参考",
            "path": "入门路径",
            "expectation": "3年预期",
            "risk": "潜在风险",
        },
        "rec_line": "- **{0}**：{1}",
        "ai_heading": "## AI时代生存指南",
        "ai_labels": {
            "skills": "- 核心技能：",
            "tools": "- 必学AI工具：",
            "cert": "- 建议认证：",
        },
        "ai_fallbacks": {
            "skills": "详见推荐职业",
            "tools": "暂无",
            "cert": "暂无",
        },
        "actions_heading": "## 下一步行动清单",
        "action_labels": {
            "today": "- 今天：",
            "1month": "- 1个月内：",
            "3months": "- 3个月内：",
            "1year": "- 1年内：",
        },
        "action_fallbacks": {
            "today": "暂无",
            "1month": "暂无",
            "3months": "暂无",
            "1year": "暂无",
        },
        "file_prefix": "职业规划报告",
        "footer": REPORT_FOOTER_ZH,
    },
    "en": {
        "title": "# Personalized Career Planning Report",
        "date": "> Generated on: ",
        "profile_heading": "## Profile",
        "profile_labels": {
            "nickname": "- Nickname: ",
            "stage": "- Current Stage: ",
            "holland": "- Holland Code: ",
            "mbti": "- MBTI Type: ",
            "anchor": "- Career Anchor: ",
            "values": "- Core Values: ",
            "city": "- City: ",
        },
        "profile_fallbacks": {
            "nickname": "Not provided",
            "stage": "Not provided",
            "holland": "Not assessed",
            "mbti": "Not assessed",
            "anchor": "Not assessed",
            "values": "Not specified",
            "city": "Not provided",
        },
        "recs_heading": "## Career Direction Recommendations",
        "rec_item_heading": "### {0}. {1} - Fit Rating: {2}",
        "rec_default_title": "Direction {0}",
        "rec_labels": {
            "reason": "Why it fits",
            "ai_rating": "AI Rating",
            "salary": "Salary Range",
            "path": "Getting Started",
            "expectation": "3-Year Outlook",
            "risk": "Potential Risks",
        },
        "rec_line": "- **{0}**: {1}",
        "ai_heading": "## AI Era Survival Guide",
        "ai_labels": {
            "skills": "- Core Skills: ",
            "tools": "- Must-Learn AI Tools: ",
            "cert": "- Recommended Certifications: ",
        },
        "ai_fallbacks": {
            "skills": "See recommended careers",
            "tools": "None",
            "cert": "None",
        },
        "actions_heading": "## Next Steps Action List",
        "action_labels": {
            "today": "- Today: ",
            "1month": "- Within 1 Month: ",
            "3months": "- Within 3 Months: ",
            "1year": "- Within 1 Year: ",
        },
        "action_fallbacks": {
            "today": "None",
            "1month": "None",
            "3months": "None",
            "1year": "None",
        },
        "file_prefix": "career_plan_report",
        "footer": REPORT_FOOTER_EN,
    },
}


def resolve_lang(value):
    """归一化用户写的语言写法，返回 (规范语言码, 是否被识别)。

    - None / 空写法 → (DEFAULT_LANG, True)：不传语言参数时保持中文（向后兼容）
    - 'zh' / 'zh-CN' / 'zh_CN' / 'EN' / 'en-US' 等 → 规范语言码，绝不判非法
    - 无法识别的写法 → (DEFAULT_LANG, False)：由调用方给出可读提示后退出
    """
    if value is None:
        return DEFAULT_LANG, True
    raw = str(value).strip().lower().replace("_", "-")
    if not raw:
        return DEFAULT_LANG, True
    if raw in LANG_ALIASES:
        return LANG_ALIASES[raw], True
    primary = raw.split("-")[0]
    if primary in SUPPORTED_LANGS:
        return primary, True
    return DEFAULT_LANG, False


def normalize_lang(value):
    """把语言写法归一到 'zh' / 'en'；无法识别时抛 ValueError。"""
    lang, ok = resolve_lang(value)
    if not ok:
        raise ValueError(
            "unsupported language: %r (supported: %s)"
            % (value, ", ".join(SUPPORTED_LANGS))
        )
    return lang


def build_recs(recs, lang=DEFAULT_LANG):
    """生成推荐方向 Markdown 片段；标签与行首随语言切换。"""
    tpl = REPORT_TEMPLATES[normalize_lang(lang)]
    lines = []
    star = chr(9733)
    for i, r in enumerate(recs, 1):
        lines.append(tpl["rec_item_heading"].format(
            i,
            r.get('title', tpl["rec_default_title"].format(i)),
            star * r.get('score', 3)))
        for key, v in [('reason', r.get('reason', '')),
                       ('ai_rating', r.get('ai_rating', '')),
                       ('salary', r.get('salary', '')),
                       ('path', r.get('path', '')),
                       ('expectation', r.get('expectation', '')),
                       ('risk', r.get('risk', ''))]:
            if v:
                lines.append(tpl["rec_line"].format(tpl["rec_labels"][key], v))
        lines.append('')
    return '\n'.join(lines)


MAX_REPORT_INPUT_CHARS = 128_000
MAX_REPORT_TEXT_CHARS = 8_000
MAX_RECOMMENDATIONS = 10


def _validate_report_data(data):
    """Validate the untrusted JSON report payload before formatting or writing files."""
    if not isinstance(data, dict):
        raise ValueError("--data 根节点必须是 JSON 对象")

    def _text(value, field, *, required=False):
        if value is None and not required:
            return
        if not isinstance(value, str):
            raise ValueError(f"{field} 必须是字符串")
        if len(value) > MAX_REPORT_TEXT_CHARS:
            raise ValueError(f"{field} 超过 {MAX_REPORT_TEXT_CHARS} 字符限制")

    if len(json.dumps(data, ensure_ascii=False)) > MAX_REPORT_INPUT_CHARS:
        raise ValueError(f"--data 超过 {MAX_REPORT_INPUT_CHARS} 字符限制")

    for field in ("nickname", "stage", "holland", "mbti", "anchor", "values", "city"):
        _text(data.get(field), field)

    ai = data.get("ai_guide", {})
    actions = data.get("actions", {})
    recommendations = data.get("recommendations", [])
    if not isinstance(ai, dict):
        raise ValueError("ai_guide 必须是对象")
    if not isinstance(actions, dict):
        raise ValueError("actions 必须是对象")
    if not isinstance(recommendations, list):
        raise ValueError("recommendations 必须是数组")
    if len(recommendations) > MAX_RECOMMENDATIONS:
        raise ValueError(f"recommendations 最多允许 {MAX_RECOMMENDATIONS} 条")

    for field in ("skills", "tools", "cert"):
        _text(ai.get(field), f"ai_guide.{field}")
    for field in ("today", "1month", "3months", "1year"):
        _text(actions.get(field), f"actions.{field}")

    for index, recommendation in enumerate(recommendations):
        prefix = f"recommendations[{index}]"
        if not isinstance(recommendation, dict):
            raise ValueError(f"{prefix} 必须是对象")
        score = recommendation.get("score", 3)
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            raise ValueError(f"{prefix}.score 必须是 1-5 的数值")
        if not math.isfinite(score) or not 1 <= score <= 5:
            raise ValueError(f"{prefix}.score 必须在 1-5 之间")
        for field in ("title", "reason", "ai_rating", "salary", "path", "expectation", "risk"):
            _text(recommendation.get(field), f"{prefix}.{field}")


def generate_report(data, lang=DEFAULT_LANG):
    _validate_report_data(data)
    """生成完整 Markdown 报告；lang 缺省为中文（向后兼容）。

    lang 接受 'zh' / 'en'，并容忍 'zh-CN' / 'en-US' 等常见写法；
    标题 / 字段标签 / fallback 文案 / 推荐条目标签与行首随语言切换。
    无法识别的语言写法抛 ValueError（绝不静默回落成中文）。
    """
    lang_key = normalize_lang(lang)
    tpl = REPORT_TEMPLATES[lang_key]
    today = datetime.now().strftime('%Y-%m-%d')
    ai = data.get('ai_guide', {})
    acts = data.get('actions', {})
    recs_md = build_recs(data.get('recommendations', []), lang_key)
    pl = tpl["profile_labels"]
    pf = tpl["profile_fallbacks"]
    al = tpl["ai_labels"]
    af = tpl["ai_fallbacks"]
    cl = tpl["action_labels"]
    cf = tpl["action_fallbacks"]
    md = [
        tpl["title"],
        '',
        tpl["date"] + today,
        '',
        '---',
        '',
        tpl["profile_heading"],
        '',
        pl["nickname"] + data.get('nickname', pf["nickname"]),
        pl["stage"] + data.get('stage', pf["stage"]),
        pl["holland"] + data.get('holland', pf["holland"]),
        pl["mbti"] + data.get('mbti', pf["mbti"]),
        pl["anchor"] + data.get('anchor', pf["anchor"]),
        pl["values"] + data.get('values', pf["values"]),
        pl["city"] + data.get('city', pf["city"]),
        '',
        '---',
        '',
        tpl["recs_heading"],
        '',
        recs_md,
        '',
        tpl["ai_heading"],
        '',
        al["skills"] + ai.get('skills', af["skills"]),
        al["tools"] + ai.get('tools', af["tools"]),
        al["cert"] + ai.get('cert', af["cert"]),
        '',
        tpl["actions_heading"],
        '',
        cl["today"] + acts.get('today', cf["today"]),
        cl["1month"] + acts.get('1month', cf["1month"]),
        cl["3months"] + acts.get('3months', cf["3months"]),
        cl["1year"] + acts.get('1year', cf["1year"]),
        '',
        '---',
        '',
        tpl["footer"],
    ]
    result = '\n'.join(md)
    if len(result) > MAX_REPORT_INPUT_CHARS:
        raise ValueError(f"生成后的报告超过 {MAX_REPORT_INPUT_CHARS} 字符限制")
    return result


def _generate_collision_resistant_name(date_str, lang=DEFAULT_LANG):
    """collision-resistant 文件名：职业规划报告_YYYYMMDD_HHMMSS_<8hex>.md

    同一秒多次导出也基本不会冲突；不再使用固定文件名避免覆盖。
    英文报告使用等价的英文文件名前缀（career_plan_report_...）。
    """
    prefix = REPORT_TEMPLATES[normalize_lang(lang)]["file_prefix"]
    time_str = datetime.now().strftime("%H%M%S")
    suffix = secrets.token_hex(4)  # 8 hex chars = 32 bits entropy
    return f"{prefix}_{date_str}_{time_str}_{suffix}.md"
# ==== SQP-3 language localization (end) ====


def _self_check():
    """只读自检：验证内部路径校验行为，**不写任何文件**。

    用途：让测试用外部进程触发内部校验逻辑（尤其是含 NUL 字节的路径 ——
    NUL 无法通过 argv 传递），而不必动态加载本模块。
    输出 JSON 报告到 stdout；exit 0 表示全部通过。
    """
    checks = {}
    allowed = _load_allowed_roots()

    # 1. NUL 字节路径必须被拒绝
    nul_path = os.path.join(os.sep, "a\x00b")
    try:
        _validate_output_dir(nul_path, allowed)
        checks["nul_rejected"] = False
    except ValueError as e:
        checks["nul_rejected"] = "NUL" in str(e)
        checks["nul_message"] = str(e)
    except Exception as e:  # noqa: BLE001
        checks["nul_rejected"] = False
        checks["nul_message"] = f"{type(e).__name__}: {e}"

    # 2. '..' 穿越必须被拒绝
    try:
        _validate_output_dir(os.path.join(DEFAULT_EXPORT_ROOT, "..", "..", "etc"), allowed)
        checks["traversal_rejected"] = False
    except ValueError as e:
        checks["traversal_rejected"] = "traversal" in str(e)
        checks["traversal_message"] = str(e)
    except Exception as e:  # noqa: BLE001
        checks["traversal_rejected"] = False
        checks["traversal_message"] = f"{type(e).__name__}: {e}"

    # 3. 默认导出根必须位于允许根之内
    checks["default_root_allowed"] = os.path.realpath(DEFAULT_EXPORT_ROOT) in [
        os.path.realpath(p) for p in allowed.values()
    ]

    ok = all(v is True for v in checks.values() if isinstance(v, bool))
    checks["all_passed"] = ok
    print(json.dumps(checks, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--data', default='{}')
    p.add_argument('--output-dir', default=DEFAULT_EXPORT_ROOT,
                   help='报告输出目录；必须位于允许根 ./exports/ 之内（默认 ./exports/）；'
                        'AIERA_EXPORT_ROOT 只能追加 ./exports/ 之内的子目录')
    p.add_argument('--lang', '--language', dest='lang', default=DEFAULT_LANG,
                   help='报告输出语言：zh（默认，中文）/ en（英文）；'
                        '兼容 zh-CN / en-US 等常见写法')
    p.add_argument('--print-default-export-root', action='store_true',
                   help='只读查询：打印默认导出根目录后退出，不生成任何文件')
    p.add_argument('--self-check', action='store_true',
                   help='只读自检：运行内部路径校验用例并输出 JSON 报告，不生成任何文件')
    p.add_argument('--print-report', action='store_true',
                   help='只读查询：把指定语言（--lang）的报告 Markdown 打到 stdout 后退出，'
                        '不创建任何目录、不写任何文件')
    args = p.parse_args()

    # 🆕 2026-10-28：只读自省参数。
    # 用途：让测试用外部进程查询 DEFAULT_EXPORT_ROOT 常量、
    # 以及触发内部校验逻辑（NUL 字节路径无法通过 argv 传递），
    # 而不必动态加载本模块（动态执行会被安全扫描器判为
    # suspicious.dynamic_code_execution / critical）。
    # 这些分支在 --data 解析与任何目录创建之前返回：纯查询、零副作用。
    if args.print_default_export_root:
        print(DEFAULT_EXPORT_ROOT)
        sys.exit(0)
    if args.self_check:
        sys.exit(_self_check())

    # 🆕 2026-11-25 SQP-3：解析语言选项（默认 zh = 中文，向后兼容）。
    #    无法识别的写法 → 明确报错退出，绝不静默产出中文报告。
    lang, lang_ok = resolve_lang(args.lang)
    if not lang_ok:
        print(f"[ERROR] 不支持的语言: {args.lang!r}（支持: {', '.join(SUPPORTED_LANGS)}）",
              file=sys.stderr)
        sys.exit(4)

    try:
        data = json.loads(args.data)
        _validate_report_data(data)
    except (json.JSONDecodeError, ValueError) as e:
        print(f"[ERROR] --data 校验失败: {e}", file=sys.stderr)
        sys.exit(2)

    # 🆕 2026-11-25 SQP-3：只读自省参数 —— 打印指定语言的报告内容后退出。
    #    本分支在**任何目录创建 / 文件写入之前**返回：纯查询、零副作用。
    #    用途：让测试用外部进程做纯函数级断言（默认语言 == zh、英文零中文、
    #    别名解析、未知语言拒绝），而不必动态加载本模块
    #    （动态执行会被安全扫描器判为 suspicious.dynamic_code_execution / critical）。
    if args.print_report:
        print(generate_report(data, lang=lang))
        sys.exit(0)

    allowed = _load_allowed_roots()
    try:
        safe_dir = _validate_output_dir(args.output_dir, allowed)
    except ValueError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        sys.exit(3)

    os.makedirs(str(safe_dir), mode=0o700, exist_ok=True)

    md = generate_report(data, lang=lang)
    date_str = datetime.now().strftime('%Y%m%d')
    filename = _generate_collision_resistant_name(date_str, lang=lang)
    target = safe_dir / filename

    # Exclusive creation: refuse to overwrite an existing file
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        fd = os.open(str(target), flags, 0o600)
    except FileExistsError:
        # 极小概率：随机冲突；再生成一次
        filename = _generate_collision_resistant_name(date_str, lang=lang)
        target = safe_dir / filename
        fd = os.open(str(target), flags, 0o600)

    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(md)
    except Exception:
        # 如果写失败，清理半成品文件
        try:
            os.unlink(str(target))
        except OSError:
            pass
        raise

    print('Markdown: ' + str(target))
